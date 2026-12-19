import asyncio

from .request import Request
from .client import _ConnectionPool, send
from .response import Response
from .cookies import CookieJar


def _merge_headers(defaults, overrides):
    headers = dict(defaults)
    for name, value in (overrides or {}).items():
        existing = next((key for key in headers if key.lower() == name.lower()), name)
        headers[existing] = value
    return headers


class Client:
    """An async HTTP client with its own connection pool and cookie jar."""

    def __init__(
        self,
        *,
        headers=None,
        cookies=None,
        max_redirects: int = 10,
        connect_timeout: float = 5.0,
        write_timeout: float = 30.0,
        read_timeout: float = 30.0,
        pool_timeout: float = 5.0,
        retries: int = 3,
        backoff_factor: float = 0.5,
        max_connections: int = 100,
        max_keepalive_connections: int = 20,
        keepalive_expiry: float = 30.0,
    ):
        self.headers = dict(headers or {})
        self.cookies = dict(cookies or {})
        self._options = {
            "max_redirects": max_redirects,
            "connect_timeout": connect_timeout,
            "write_timeout": write_timeout,
            "read_timeout": read_timeout,
            "pool_timeout": pool_timeout,
            "retries": retries,
            "backoff_factor": backoff_factor,
        }
        self._pool = _ConnectionPool(
            max_connections=max_connections,
            max_keepalive_connections=max_keepalive_connections,
            keepalive_expiry=keepalive_expiry,
        )
        self._cookie_jar = CookieJar()
        self._cookie_jar_lock = asyncio.Lock()
        self._closed = False

    async def request(
        self,
        method: str,
        url: str,
        *,
        params=None,
        headers=None,
        json=None,
        data=None,
        cookies=None,
        max_redirects=None,
        connect_timeout=None,
        write_timeout=None,
        read_timeout=None,
        pool_timeout=None,
        retries=None,
        backoff_factor=None,
    ) -> Response:
        if self._closed:
            raise RuntimeError("Client is closed")

        request = Request(
            method,
            url,
            headers=_merge_headers(self.headers, headers),
            params=params,
            json=json,
            data=data,
            cookies={**self.cookies, **(cookies or {})},
        )
        options = {
            name: value if value is not None else self._options[name]
            for name, value in (
                ("max_redirects", max_redirects),
                ("connect_timeout", connect_timeout),
                ("write_timeout", write_timeout),
                ("read_timeout", read_timeout),
                ("pool_timeout", pool_timeout),
                ("retries", retries),
                ("backoff_factor", backoff_factor),
            )
        }
        return await send(
            request,
            **options,
            pool=self._pool,
            cookie_jar=self._cookie_jar,
            cookie_jar_lock=self._cookie_jar_lock,
        )

    async def get(self, url: str, **kwargs) -> Response:
        return await self.request("GET", url, **kwargs)

    async def post(self, url: str, **kwargs) -> Response:
        return await self.request("POST", url, **kwargs)

    async def put(self, url: str, **kwargs) -> Response:
        return await self.request("PUT", url, **kwargs)

    async def delete(self, url: str, **kwargs) -> Response:
        return await self.request("DELETE", url, **kwargs)

    async def patch(self, url: str, **kwargs) -> Response:
        return await self.request("PATCH", url, **kwargs)

    async def head(self, url: str, **kwargs) -> Response:
        return await self.request("HEAD", url, **kwargs)

    async def close(self) -> None:
        if not self._closed:
            self._closed = True
            await self._pool.close()

    async def __aenter__(self) -> "Client":
        if self._closed:
            raise RuntimeError("Client is closed")
        return self

    async def __aexit__(self, exc_type, exc_value, traceback) -> None:
        await self.close()


async def request(
    method: str,
    url: str,
    *,
    params=None, headers=None, json=None, data=None, cookies=None,
    max_redirects: int = 10,
    connect_timeout: float = 5.0,
    write_timeout: float = 30.0,
    read_timeout: float = 30.0,
    pool_timeout: float = 5.0,
    retries: int = 3,
    backoff_factor: float = 0.5,
) -> Response:
    req = Request(
        method,
        url,
        headers=headers,
        params=params,
        json=json,
        data=data,
        cookies=cookies,
    )
    return await send(
        req,
        max_redirects=max_redirects,
        retries=retries,
        connect_timeout=connect_timeout,
        write_timeout=write_timeout,
        read_timeout=read_timeout,
        pool_timeout=pool_timeout,
        backoff_factor=backoff_factor,
    )

async def get(url: str, **kwargs) -> Response:
    return await request("GET", url, **kwargs)

async def post(url: str, **kwargs) -> Response:
    return await request("POST", url, **kwargs)

async def put(url: str, **kwargs) -> Response:
    return await request("PUT", url, **kwargs)

async def delete(url: str, **kwargs) -> Response:
    return await request("DELETE", url, **kwargs)

async def patch(url: str, **kwargs) -> Response:
    return await request("PATCH", url, **kwargs)

async def head(url: str, **kwargs) -> Response:
    return await request("HEAD", url, **kwargs)
