import pytest
import pytest_asyncio
from httpx import AsyncClient, ASGITransport
from unittest.mock import AsyncMock, MagicMock
import redis.asyncio as redis

from app.main import app
from app.services.redis_client import RedisClient


class FakeRedis:
    """In-memory fake Redis for testing."""

    def __init__(self):
        self.data = {}
        self.sets = {}
        self.sorted_sets = {}
        self.hashes = {}

    async def ping(self):
        return True

    async def get(self, key):
        return self.data.get(key)

    async def set(self, key, value, ex=None):
        self.data[key] = value
        return True

    async def incr(self, key):
        self.data[key] = str(int(self.data.get(key, 0)) + 1)
        return int(self.data[key])

    async def expire(self, key, seconds):
        return True

    async def delete(self, key):
        if key in self.data:
            del self.data[key]
        if key in self.hashes:
            del self.hashes[key]
        return 1

    async def exists(self, key):
        return key in self.hashes or key in self.data

    async def sadd(self, key, *values):
        if key not in self.sets:
            self.sets[key] = set()
        self.sets[key].update(values)
        return len(values)

    async def srem(self, key, *values):
        if key in self.sets:
            for v in values:
                self.sets[key].discard(v)
        return len(values)

    async def smembers(self, key):
        return self.sets.get(key, set())

    async def zadd(self, key, mapping):
        if key not in self.sorted_sets:
            self.sorted_sets[key] = []
        for member, score in mapping.items():
            self.sorted_sets[key].append((score, member))
        self.sorted_sets[key].sort(key=lambda x: x[0])
        return len(mapping)

    async def zrevrange(self, key, start, stop):
        if key not in self.sorted_sets:
            return []
        items = sorted(self.sorted_sets[key], key=lambda x: x[0], reverse=True)
        return [item[1] for item in items[start:stop + 1]]

    async def zrangebyscore(self, key, min, max, start=0, num=100):
        if key not in self.sorted_sets:
            return []
        items = [item for item in self.sorted_sets[key] if min <= item[0] <= max]
        return [item[1] for item in items[start:start + num]]

    async def hset(self, key, mapping=None, **kwargs):
        if key not in self.hashes:
            self.hashes[key] = {}
        if mapping:
            self.hashes[key].update(mapping)
        self.hashes[key].update(kwargs)
        return len(mapping or kwargs)

    async def hsetnx(self, key, field, value):
        if key not in self.hashes:
            self.hashes[key] = {}
        if field not in self.hashes[key]:
            self.hashes[key][field] = value
            return 1
        return 0

    async def hincrby(self, key, field, amount):
        if key not in self.hashes:
            self.hashes[key] = {}
        self.hashes[key][field] = str(int(self.hashes[key].get(field, 0)) + amount)
        return int(self.hashes[key][field])

    async def hgetall(self, key):
        return self.hashes.get(key, {})

    def pipeline(self):
        return FakePipeline(self)

    async def close(self):
        pass


class FakePipeline:
    def __init__(self, redis_instance):
        self.redis = redis_instance
        self.commands = []

    def zadd(self, key, mapping):
        self.commands.append(("zadd", key, mapping))
        return self

    def sadd(self, key, *values):
        self.commands.append(("sadd", key, values))
        return self

    def hset(self, key, mapping=None, **kwargs):
        self.commands.append(("hset", key, mapping or kwargs))
        return self

    def hsetnx(self, key, field, value):
        self.commands.append(("hsetnx", key, field, value))
        return self

    def hincrby(self, key, field, amount):
        self.commands.append(("hincrby", key, field, amount))
        return self

    def incr(self, key):
        self.commands.append(("incr", key))
        return self

    def expire(self, key, seconds):
        self.commands.append(("expire", key, seconds))
        return self

    def delete(self, key):
        self.commands.append(("delete", key))
        return self

    def srem(self, key, *values):
        self.commands.append(("srem", key, values))
        return self

    def get(self, key):
        self.commands.append(("get", key))
        return self

    async def execute(self):
        results = []
        for cmd in self.commands:
            if cmd[0] == "zadd":
                result = await self.redis.zadd(cmd[1], cmd[2])
            elif cmd[0] == "sadd":
                result = await self.redis.sadd(cmd[1], *cmd[2])
            elif cmd[0] == "hset":
                result = await self.redis.hset(cmd[1], mapping=cmd[2])
            elif cmd[0] == "hsetnx":
                result = await self.redis.hsetnx(cmd[1], cmd[2], cmd[3])
            elif cmd[0] == "hincrby":
                result = await self.redis.hincrby(cmd[1], cmd[2], cmd[3])
            elif cmd[0] == "incr":
                result = await self.redis.incr(cmd[1])
            elif cmd[0] == "expire":
                result = await self.redis.expire(cmd[1], cmd[2])
            elif cmd[0] == "delete":
                result = await self.redis.delete(cmd[1])
            elif cmd[0] == "srem":
                result = await self.redis.srem(cmd[1], *cmd[2])
            elif cmd[0] == "get":
                result = await self.redis.get(cmd[1])
            else:
                result = None
            results.append(result)
        self.commands = []
        return results


@pytest.fixture
def fake_redis():
    return FakeRedis()


@pytest_asyncio.fixture
async def client(fake_redis):
    # Override the Redis client
    async def get_fake_redis():
        return fake_redis

    RedisClient._instance = fake_redis

    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as ac:
        yield ac

    RedisClient._instance = None
