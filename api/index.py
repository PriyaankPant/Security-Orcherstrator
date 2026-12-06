"""Vercel entrypoint: exposes the FastAPI app from education-security-project/ as a serverless function."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "education-security-project"))

from app.interface.api import app  # noqa: E402,F401
