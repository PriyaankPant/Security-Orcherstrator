"""Vercel entrypoint: exposes the FastAPI app from education-security-project/ as a serverless function.

vercel.json rewrites every URL to /api/index?__p=<original path>; this wrapper restores the original
path so FastAPI's normal routing works."""
import sys
from pathlib import Path
from urllib.parse import parse_qsl, urlencode

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "education-security-project"))

from app.interface.api import app as fastapi_app  # noqa: E402


async def app(scope, receive, send):
    if scope["type"] == "http":
        pairs = parse_qsl(scope.get("query_string", b"").decode(), keep_blank_values=True)
        orig = next((v for k, v in pairs if k == "__p"), None)
        if orig is not None:
            rest = [(k, v) for k, v in pairs if k != "__p"]
            path = "/" + orig.lstrip("/")
            scope = dict(scope, path=path, raw_path=path.encode(), query_string=urlencode(rest).encode())
    await fastapi_app(scope, receive, send)
