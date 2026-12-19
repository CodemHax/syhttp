import asyncio
import unittest

from syhttp import get


async def _read_request(reader):
    head = await reader.readuntil(b"\r\n\r\n")
    return head.decode("iso-8859-1")


class ClientTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.servers = []

    async def asyncTearDown(self):
        for server in self.servers:
            server.close()
            await server.wait_closed()

    async def start_server(self, handler):
        server = await asyncio.start_server(handler, "127.0.0.1", 0)
        self.servers.append(server)
        host, port = server.sockets[0].getsockname()[:2]
        return f"http://{host}:{port}"

    async def test_reads_chunked_body_without_waiting_for_connection_close(self):
        async def handler(reader, writer):
            await _read_request(reader)
            writer.write(
                b"HTTP/1.1 200 OK\r\n"
                b"Transfer-Encoding: chunked\r\n"
                b"Connection: keep-alive\r\n\r\n"
                b"5\r\nhello\r\n0\r\n\r\n"
            )
            await writer.drain()
            await asyncio.sleep(0.5)
            writer.close()

        base_url = await self.start_server(handler)

        response = await asyncio.wait_for(
            get(base_url, retries=1, read_timeout=1),
            timeout=0.25,
        )

        self.assertEqual(response.content, b"hello")

    async def test_cross_origin_redirect_does_not_forward_credentials(self):
        forwarded_headers = []

        async def destination(reader, writer):
            forwarded_headers.append(await _read_request(reader))
            writer.write(
                b"HTTP/1.1 200 OK\r\nContent-Length: 0\r\nConnection: close\r\n\r\n"
            )
            await writer.drain()
            writer.close()

        destination_url = await self.start_server(destination)

        async def redirect(reader, writer):
            await _read_request(reader)
            response = (
                "HTTP/1.1 302 Found\r\n"
                f"Location: {destination_url}/landing\r\n"
                "Content-Length: 0\r\n"
                "Connection: close\r\n\r\n"
            )
            writer.write(response.encode())
            await writer.drain()
            writer.close()

        redirect_url = await self.start_server(redirect)
        await get(
            redirect_url,
            headers={
                "Authorization": "******",
                "Cookie": "session=secret",
                "Host": "custom.invalid",
            },
            retries=1,
        )

        self.assertEqual(len(forwarded_headers), 1)
        headers = forwarded_headers[0].lower()
        self.assertNotIn("authorization:", headers)
        self.assertNotIn("cookie:", headers)
        self.assertNotIn("host: custom.invalid", headers)

    async def test_skips_informational_response_before_final_response(self):
        async def handler(reader, writer):
            await _read_request(reader)
            writer.write(
                b"HTTP/1.1 100 Continue\r\n\r\n"
                b"HTTP/1.1 200 OK\r\n"
                b"Content-Length: 2\r\n"
                b"Connection: close\r\n\r\n"
                b"ok"
            )
            await writer.drain()
            writer.close()

        response = await get(await self.start_server(handler), retries=1)

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.content, b"ok")
