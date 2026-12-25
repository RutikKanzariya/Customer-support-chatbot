"""Load settings from .env, without overriding variables already set."""
import os
from pathlib import Path


def load_env(path=Path(__file__).resolve().parents[1] / ".env"):
    if not path.exists():
        return  # hosting services set the variables themselves
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        name, separator, value = line.strip().partition("=")
        value = value.strip().strip("\"'")
        if separator and value and not name.startswith("#"):
            os.environ.setdefault(name.strip(), value)


load_env()
