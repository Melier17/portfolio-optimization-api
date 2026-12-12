"""Tests for the ASGI request body size guard."""

import asyncio
from typing import Any

from fastapi.testclient import TestClient

from portfolio_optimizer.api.middleware import RequestBodyLimitMiddleware
from portfolio_optimizer.core.config import MAX_REQUEST_BODY_BYTES
from portfolio_optimizer.main import app

client = TestClient(app)


def test_declared_oversized_request_is_rejected_before_route_parsing() -> None:
    response = client.post(
        "/optimize-portfolio",
        content=b"x" * (MAX_REQUEST_BODY_BYTES + 1),
        headers={"content-type": "application/octet-stream"},
    )

    assert response.status_code == 413
    assert response.json()["detail"] == "Request body exceeds the configured size limit."


def test_streaming_body_without_content_length_is_limited() -> None:
    async def run_request() -> list[dict[str, Any]]:
        messages = [
            {"type": "http.request", "body": b"x" * 8, "more_body": True},
            {"type": "http.request", "body": b"y" * 3, "more_body": True},
        ]

        async def receive() -> dict[str, Any]:
            return messages.pop(0)

        sent: list[dict[str, Any]] = []

        async def send(message: dict[str, Any]) -> None:
            sent.append(message)

        async def downstream(
            scope: dict[str, Any],
            receive: Any,
            send: Any,
        ) -> None:
            while True:
                message = await receive()
                if message["type"] == "http.request" and not message.get("more_body", False):
                    break
            await send({"type": "http.response.start", "status": 200, "headers": []})
            await send({"type": "http.response.body", "body": b"ok"})

        middleware = RequestBodyLimitMiddleware(downstream, max_body_bytes=10)
        scope = {
            "type": "http",
            "asgi": {"version": "3.0"},
            "http_version": "1.1",
            "method": "POST",
            "scheme": "http",
            "path": "/upload",
            "raw_path": b"/upload",
            "query_string": b"",
            "root_path": "",
            "headers": [],
            "server": ("testserver", 80),
            "client": ("testclient", 12345),
        }
        await middleware(scope, receive, send)
        return sent

    sent = asyncio.run(run_request())

    assert sent[0]["type"] == "http.response.start"
    assert sent[0]["status"] == 413
    assert sent[1]["type"] == "http.response.body"
    assert sent[1]["body"] == (
        b'{"detail":"Request body exceeds the configured size limit."}'
    )
