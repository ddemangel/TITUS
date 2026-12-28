"""Small JSON client and loopback development server for trusted programs."""

import http.client
import json
from collections import deque
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor
from concurrent.futures import wait as wait_for
from decimal import Decimal
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import urlsplit

from .data import json_parse, json_text
from .syntax import TitusError

LIMIT = 1024 * 1024
TIMEOUT = 5


def address(url, *, declaration=False, listen=False):
    if (
        not isinstance(url, str)
        or not url
        or not url.isascii()
        or any(ord(c) <= 32 or ord(c) == 127 or c in "#\\@" for c in url)
    ):
        raise TitusError("expected an ASCII HTTP origin or URL")
    if declaration and not listen and "://" not in url:
        url = "https://" + url
    parts = urlsplit(url)
    host = parts.hostname
    if not host or parts.scheme not in ("https", "http"):
        raise TitusError("expected an HTTPS URL")
    if not all(c.isalnum() or c in ".-" for c in host) or parts.netloc.endswith(":"):
        raise TitusError("expected a host and optional port")
    if parts.scheme == "http" and host != "127.0.0.1":
        raise TitusError("HTTP is available only on 127.0.0.1")
    if listen and (parts.scheme != "http" or host != "127.0.0.1" or parts.port is None):
        raise TitusError("use a loopback listener such as http://127.0.0.1:8080")
    if declaration and (parts.path not in ("", "/") or "?" in url):
        raise TitusError("declare an origin without a path or query")
    port = parts.port if parts.port is not None else (443 if parts.scheme == "https" else 80)
    if port == 0 and not listen:
        raise TitusError("invalid destination port")
    path = (parts.path or "/") + (("?" + parts.query) if parts.query else "")
    return (parts.scheme, host, port), path


def request(origin, path, body=None):
    scheme, host, port = origin
    cls = http.client.HTTPSConnection if scheme == "https" else http.client.HTTPConnection
    conn = cls(host, port, timeout=TIMEOUT)
    headers = {"Accept": "application/json", "Connection": "close"}
    if body is not None:
        if len(body) > LIMIT:
            raise TitusError("JSON request exceeds 1 MiB")
        headers["Content-Type"] = "application/json"
    try:
        conn.request("GET" if body is None else "POST", path, body, headers)
        with conn.getresponse() as response:
            if not 200 <= response.status < 300:
                raise TitusError(f"HTTP {response.status}")
            content = response.headers.get_content_type()
            if content != "application/json" and not content.endswith("+json"):
                raise TitusError("expected a JSON response")
            raw = response.read(LIMIT + 1)
            if len(raw) > LIMIT:
                raise TitusError("JSON response exceeds 1 MiB")
            return json_parse(raw.decode("utf-8"))
    except (http.client.HTTPException, OSError) as exc:
        raise TitusError(f"HTTP request failed ({type(exc).__name__})") from None
    finally:
        conn.close()


class Network:
    def __init__(self, runtime):
        self.runtime = runtime
        self.pool = None
        self.jobs = set()
        self.streaming = set()

    def close(self):
        if self.pool:
            self.pool.shutdown(wait=True, cancel_futures=True)
        self.jobs.clear()
        self.streaming.clear()

    def target(self, url):
        origin, path = address(url)
        if origin not in self.runtime.allowed["network"]:
            raise TitusError("permission denied: declare the exact network origin")
        return origin, path

    def _submit(self, target):
        if len(self.jobs) + len(self.streaming) >= 16:
            raise TitusError("wait for a request before starting more than 16")
        if not self.pool:
            self.pool = ThreadPoolExecutor(max_workers=4)
        return self.pool.submit(request, *target)

    def get_json_async(self, url):
        job = self._submit(self.target(url))
        self.jobs.add(job)
        return job

    def _ordered(self, targets, width):
        # Only the active window holds response bodies. Early return or a failed
        # response cancels queued work. Running reads finish before slots reopen.
        pending = deque()
        try:
            for target in targets:
                if len(pending) == width:
                    job = pending[0]
                    result = job.result()
                    pending.popleft()
                    self.streaming.discard(job)
                    del job
                    yield result
                    del result
                job = self._submit(target)
                pending.append(job)
                self.streaming.add(job)
            while pending:
                job = pending[0]
                result = job.result()
                pending.popleft()
                self.streaming.discard(job)
                del job
                yield result
                del result
        finally:
            running = [job for job in pending if not job.cancel()]
            if running:
                wait_for(running)
            self.streaming.difference_update(pending)

    def get_json_many(self, urls):
        if not isinstance(urls, list) or len(urls) + len(self.jobs) + len(self.streaming) > 16:
            raise TitusError("get_json_many expects a list within the 16 pending request limit")
        targets = [self.target(url) for url in urls]
        return list(self._ordered(targets, 16))

    def get_json_stream(self, urls, width=Decimal(4)):
        if (
            not isinstance(urls, list)
            or not isinstance(width, Decimal)
            or not 1 <= width <= 4
            or width != int(width)
        ):
            raise TitusError("get_json_stream expects a list and a width of 1 to 4")
        # Snapshot the URLs to avoid reading new input if a caller mutates the list.
        targets = tuple(self.target(url) for url in urls)
        if min(int(width), len(targets)) + len(self.jobs) + len(self.streaming) > 16:
            raise TitusError("not enough free request slots")
        return self._ordered(targets, int(width))

    def _pending(self, job):
        if not any(j is job for j in self.jobs):
            raise TitusError("wait expects a pending request")

    def wait(self, job):
        self._pending(job)
        self.jobs.remove(job)
        return job.result()

    def wait_any(self, jobs):
        if not isinstance(jobs, list) or not 1 <= len(jobs) <= 16:
            raise TitusError("wait_any expects 1 to 16 pending requests")
        for job in jobs:
            self._pending(job)
        done, _ = wait_for(jobs, return_when=FIRST_COMPLETED)
        return Decimal(next(i for i, job in enumerate(jobs) if job in done))

    def cancel(self, job):
        self._pending(job)
        if not job.cancel():
            return False
        self.jobs.remove(job)
        return True

    def functions(self):
        return {
            "get_json": lambda url: request(*self.target(url)),
            "post_json": lambda url, value: request(*self.target(url), json_text(value).encode()),
            "get_json_async": self.get_json_async,
            "wait": self.wait,
            "cancel": self.cancel,
            "wait_any": self.wait_any,
            "get_json_stream": self.get_json_stream,
            "get_json_many": self.get_json_many,
            "serve_json": self.serve,
        }

    def serve(self, origin, handler, count=Decimal(0)):
        _, host, port = self.runtime.path("listen", origin)
        if (
            not callable(handler)
            or not isinstance(count, Decimal)
            or not 0 <= count <= 100000
            or count != count.to_integral_value()
        ):
            raise TitusError("use serve_json(origin, handler, request_count)")

        class Endpoint(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def setup(self):
                self.request.settimeout(TIMEOUT)
                super().setup()

            def send(self, code, payload):
                self.send_response(code)
                self.send_header("Content-Type", "application/json; charset=utf-8")
                self.send_header("Content-Length", str(len(payload)))
                self.send_header("Connection", "close")
                self.send_header("Cache-Control", "no-store")
                self.send_header("X-Content-Type-Options", "nosniff")
                self.end_headers()
                self.wfile.write(payload)

            def error_json(self, code):
                self.send(code, json.dumps({"error": code}).encode())

            def do_GET(self):
                if (
                    self.headers.get("Host") != f"127.0.0.1:{self.server.server_port}"
                    or "Origin" in self.headers
                    or "Transfer-Encoding" in self.headers
                    or len(self.headers.get_all("Content-Length", [])) > 1
                ):
                    return self.error_json(403)
                body = None
                if self.command == "POST":
                    if self.headers.get_content_type() != "application/json":
                        return self.error_json(415)
                    size = self.headers.get("Content-Length", "")
                    if not size.isdecimal() or len(size) > 8 or int(size) > LIMIT:
                        return self.error_json(413)
                    try:
                        body = json_parse(self.rfile.read(int(size)).decode("utf-8"))
                    except (ValueError, TitusError, RecursionError):
                        return self.error_json(400)
                try:
                    value = handler({"method": self.command, "path": self.path, "body": body})
                    code = 200
                    if isinstance(value, dict) and set(value) == {"status", "data"}:
                        code = value["status"]
                        if (
                            not isinstance(code, Decimal)
                            or not 200 <= code <= 599
                            or code != int(code)
                        ):
                            raise TitusError("invalid response status")
                        code, value = int(code), value["data"]
                    raw = json_text(value).encode()
                    if len(raw) > LIMIT:
                        raise TitusError("reply too large")
                except (TitusError, ValueError, TypeError, RecursionError):
                    return self.error_json(500)
                self.send(code, raw)

            do_POST = do_GET

        class LocalServer(HTTPServer):
            timed_out = False

            def handle_timeout(self):
                self.timed_out = True

        with LocalServer((host, port), Endpoint) as server:
            url = f"http://127.0.0.1:{server.server_port}"
            print("TITUS API", url, flush=True)
            server.timeout = 15 if count else None
            if count:
                for _ in range(int(count)):
                    server.handle_request()
                    if server.timed_out:
                        raise TitusError("local API timed out waiting for a request")
            else:
                server.serve_forever()
        return True
