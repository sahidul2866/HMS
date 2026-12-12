import re

import pytest

from app.core.config import DEFAULT_DEVELOPMENT_FRONTEND_ORIGIN_REGEX


@pytest.mark.parametrize(
    "origin",
    [
        "http://localhost:4200",
        "http://127.0.0.1:4200",
        "http://172.17.224.1:4200",
        "http://192.168.1.25:4300",
        "https://10.20.30.40:443",
    ],
)
def test_development_cors_accepts_local_frontend_origins(origin: str) -> None:
    assert re.fullmatch(DEFAULT_DEVELOPMENT_FRONTEND_ORIGIN_REGEX, origin)


@pytest.mark.parametrize(
    "origin",
    [
        "https://172.17.224.1.example.com:4200",
        "https://8.8.8.8:4200",
        "http://172.15.1.1:4200",
    ],
)
def test_development_cors_rejects_non_local_frontend_origins(origin: str) -> None:
    assert not re.fullmatch(DEFAULT_DEVELOPMENT_FRONTEND_ORIGIN_REGEX, origin)
