
import hashlib
import logging
import os
from uuid import uuid4

from redis.asyncio import Redis
from redis.exceptions import RedisError


logger = logging.getLogger("finsight.security")


RATE_LIMIT_SCRIPT = """
local key = KEYS[1]

local limit = tonumber(ARGV[1])
local window = tonumber(ARGV[2])
local member = ARGV[3]

local clock = redis.call('TIME')

local now = tonumber(clock[1]) * 1000
    + math.floor(tonumber(clock[2]) / 1000)

redis.call(
    'ZREMRANGEBYSCORE',
    key,
    '-inf',
    now - window
)

local count = redis.call('ZCARD', key)

if count >= limit then

    local oldest = redis.call(
        'ZRANGE', key, 0, 0, 'WITHSCORES'
    )

    local retry = math.max(
        1,
        math.ceil(
            (tonumber(oldest[2]) + window - now) / 1000
        )
    )

    return {0, retry}

end

redis.call('ZADD', key, now, member)

redis.call('PEXPIRE', key, window)

return {1, 0}
"""


class RateLimitUnavailable(Exception):

    pass


class RedisRateLimiter:

    def __init__(self, redis_url):

        self.client = Redis.from_url(

            redis_url,

            decode_responses=True,

            socket_connect_timeout=2,

            socket_timeout=2,

            health_check_interval=30,

            max_connections=50

        )

        self.script = self.client.register_script(
            RATE_LIMIT_SCRIPT
        )

    async def allow(self, key, limit, window):

        identity = hashlib.sha256(

            repr(key).encode("utf-8")

        ).hexdigest()

        redis_key = (
            f"finsight:rate_limit:{identity}"
        )

        try:

            result = await self.script(

                keys=[redis_key],

                args=[
                    limit,
                    window * 1000,
                    str(uuid4())
                ]

            )

            return bool(result[0]), int(result[1])

        except RedisError as exc:

            logger.error(
                "Redis rate limiter unavailable"
            )

            raise RateLimitUnavailable(
                "Rate limiting service unavailable."
            ) from exc

    async def close(self):

        await self.client.aclose()


def create_rate_limiter(memory_limiter):

    redis_url = os.getenv(
        "REDIS_URL", ""
    ).strip()

    if redis_url:

        logger.info(
            "Redis distributed rate limiting enabled"
        )

        return RedisRateLimiter(redis_url)

    if os.getenv(
        "APP_ENV", "development"
    ).lower() == "production":

        raise RuntimeError(
            "REDIS_URL is required in production."
        )

    logger.info(
        "Using local in-memory rate limiting"
    )

    return memory_limiter()
