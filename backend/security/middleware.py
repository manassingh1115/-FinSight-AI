
import asyncio
import logging
import os
import time

from collections import OrderedDict, deque
from uuid import uuid4

from starlette.responses import JSONResponse

from backend.security.redis_limiter import (
    create_rate_limiter,
    RateLimitUnavailable
)


logger = logging.getLogger("finsight.security")


class RateLimiter:

    def __init__(self):

        self.requests = OrderedDict()
        self.lock = asyncio.Lock()
        self.max_keys = 20000

    async def allow(self, key, limit, window):

        now = time.monotonic()

        async with self.lock:

            while self.requests:

                oldest_key = next(iter(self.requests))
                oldest = self.requests[oldest_key]

                if oldest and now - oldest[-1] < 60:
                    break

                self.requests.popitem(last=False)

            if key not in self.requests:

                if len(self.requests) >= self.max_keys:
                    return False, 60

                self.requests[key] = deque()

            timestamps = self.requests[key]

            while timestamps and now - timestamps[0] >= window:

                timestamps.popleft()

            if len(timestamps) >= limit:

                retry_after = max(

                    1,

                    int(window - (now - timestamps[0])) + 1

                )

                return False, retry_after

            timestamps.append(now)

            self.requests.move_to_end(key)

            return True, 0


class SecurityMiddleware:

    MAX_BODY_SIZE = 1024 * 1024

    def __init__(self, app):

        self.app = app

        self.limiter = create_rate_limiter(
            RateLimiter
        )

        self.production = (

            os.getenv(
                "APP_ENV", "development"
            ).lower() == "production"

        )

    def get_policy(self, path, method):

        path = path.rstrip("/")

        if method == "POST":

            if path == "/api/auth/login":
                return "login", 5, 60

            if path == "/api/auth/register":
                return "register", 3, 60

            if path == "/api/auth/refresh":
                return "refresh", 20, 60

            if path in (

                "/api/account/change-password",

                "/api/account/logout-all"

            ):

                return "account_security", 5, 60

        return "general", 120, 60

    def security_headers(
        self,
        headers,
        request_id,
        path
    ):

        values = {

            b"x-content-type-options": b"nosniff",

            b"x-frame-options": b"DENY",

            b"referrer-policy": b"no-referrer",

            b"permissions-policy": (
                b"camera=(), microphone=(), geolocation=()"
            ),

            b"x-request-id": request_id.encode()

        }

        if path.startswith("/api/"):

            values[b"cache-control"] = b"no-store"

            values[b"content-security-policy"] = (

                b"default-src 'none'; "

                b"frame-ancestors 'none'; "

                b"base-uri 'none'"

            )

        if self.production:

            values[b"strict-transport-security"] = (
                b"max-age=31536000"
            )

        headers = [

            (key, value)

            for key, value in headers

            if key.lower() not in values

        ]

        headers.extend(values.items())

        return headers

    async def __call__(self, scope, receive, send):

        if scope["type"] == "lifespan":

            async def lifespan_send(message):

                if message["type"] == "lifespan.shutdown.complete":

                    close = getattr(
                        self.limiter, "close", None
                    )

                    if close:
                        await close()

                await send(message)

            await self.app(
                scope,
                receive,
                lifespan_send
            )

            return

        if scope["type"] != "http":

            await self.app(scope, receive, send)

            return

        request_id = str(uuid4())

        started = time.monotonic()

        path = scope.get("path", "")

        method = scope.get("method", "GET")

        client = scope.get("client")

        client_ip = client[0] if client else "unknown"

        status_code = 500

        async def secure_send(message):

            nonlocal status_code

            if message["type"] == "http.response.start":

                status_code = message["status"]

                message["headers"] = self.security_headers(

                    message.get("headers", []),

                    request_id,

                    path

                )

            await send(message)

        async def reject(status, detail, headers=None):

            response = JSONResponse(

                status_code=status,

                content={

                    "detail": detail,

                    "request_id": request_id

                },

                headers=headers

            )

            await response(
                scope,
                receive,
                secure_send
            )

        try:

            health_paths = {

                "/health",

                "/api/auth/health",

                "/api/analysis/health"

            }

            if (

                path.startswith("/api/")

                and method != "OPTIONS"

                and not (
                    method == "GET"
                    and path in health_paths
                )

            ):

                policy, limit, window = self.get_policy(
                    path,
                    method
                )

                try:

                    allowed, retry_after = (
                        await self.limiter.allow(

                            (client_ip, policy),

                            limit,

                            window

                        )
                    )

                except RateLimitUnavailable:

                    await reject(

                        503,

                        "Service temporarily unavailable.",

                        {"Retry-After": "5"}

                    )

                    return

                if not allowed:

                    logger.warning(

                        "Rate limit exceeded: policy=%s request_id=%s",

                        policy,

                        request_id

                    )

                    await reject(

                        429,

                        "Too many requests. Please try again later.",

                        {"Retry-After": str(retry_after)}

                    )

                    return

            headers = dict(
                scope.get("headers", [])
            )

            content_length = headers.get(
                b"content-length"
            )

            if content_length is not None:

                try:

                    length = int(content_length)

                    if length < 0:
                        raise ValueError()

                except ValueError:

                    await reject(
                        400,
                        "Invalid Content-Length."
                    )

                    return

                if length > self.MAX_BODY_SIZE:

                    await reject(
                        413,
                        "Request payload too large."
                    )

                    return

            if method in (
                "POST", "PUT", "PATCH", "DELETE"
            ):

                body = bytearray()

                while True:

                    message = await receive()

                    if message["type"] == "http.disconnect":
                        return

                    if message["type"] != "http.request":
                        continue

                    chunk = message.get("body", b"")

                    if len(body) + len(chunk) > self.MAX_BODY_SIZE:

                        await reject(
                            413,
                            "Request payload too large."
                        )

                        return

                    body.extend(chunk)

                    if not message.get("more_body", False):
                        break

                delivered = False

                async def replay_receive():

                    nonlocal delivered

                    if not delivered:

                        delivered = True

                        return {

                            "type": "http.request",

                            "body": bytes(body),

                            "more_body": False

                        }

                    return await receive()

                await self.app(

                    scope,

                    replay_receive,

                    secure_send

                )

            else:

                await self.app(

                    scope,

                    receive,

                    secure_send

                )

        finally:

            elapsed_ms = (

                time.monotonic() - started

            ) * 1000

            logger.info(

                "request_id=%s method=%s status=%s duration_ms=%.2f",

                request_id,

                method,

                status_code,

                elapsed_ms

            )
