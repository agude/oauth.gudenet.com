"""Run the real script on small sites, because CI publishes whatever it accepts."""

import json
import subprocess
import sys
from pathlib import Path
from typing import Any

import pytest

SCRIPT = Path(__file__).parents[1] / "scripts" / "check_site.py"
PUBLIC_KEY = {"kty": "EC", "crv": "P-256", "x": "synthetic-x", "y": "synthetic-y"}


def make_client(**changes: Any) -> dict[str, Any]:
    return {
        "client_id": "https://oauth.gudenet.com/app/client.json",
        "redirect_uris": ["https://app.example/callback"],
        "dpop_bound_access_tokens": True,
        "jwks": {"keys": [PUBLIC_KEY]},
        **changes,
    }


def write(site: Path, text: str, name: str = "app/client.json") -> None:
    path = site / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding="utf-8")


def check(site: Path) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [sys.executable, SCRIPT, site], capture_output=True, text=True, check=False
    )


def test_accepts_a_correct_client(tmp_path: Path) -> None:
    write(tmp_path, json.dumps(make_client()))
    result = check(tmp_path)
    assert (result.returncode, result.stderr) == (0, "")


@pytest.mark.parametrize(
    ("changes", "fault"),
    [
        ({"client_id": "https://oauth.gudenet.com/other.json"}, "client_id"),
        ({"redirect_uris": []}, "redirect_uris"),
        ({"redirect_uris": ["http://app.example/callback"]}, "redirect_uris"),
        ({"dpop_bound_access_tokens": False}, "dpop_bound_access_tokens"),
        ({"jwks": {"keys": [{**PUBLIC_KEY, "d": "synthetic"}]}}, "PRIVATE KEY"),
    ],
)
def test_refuses_a_wrong_client(tmp_path: Path, changes: dict[str, Any], fault: str) -> None:
    write(tmp_path, json.dumps(make_client(**changes)))
    result = check(tmp_path)
    assert result.returncode == 1
    assert fault in result.stderr


@pytest.mark.parametrize("text", ["", "{", "[]"])
def test_refuses_a_file_that_is_not_a_json_object(tmp_path: Path, text: str) -> None:
    write(tmp_path, text)
    assert check(tmp_path).returncode == 1


def test_refuses_a_stray_file_beside_a_correct_client(tmp_path: Path) -> None:
    write(tmp_path, json.dumps(make_client()))
    write(tmp_path, "synthetic", name="app/client-key.pem")
    result = check(tmp_path)
    assert result.returncode == 1
    assert "client-key.pem" in result.stderr


def test_refuses_an_empty_site(tmp_path: Path) -> None:
    assert check(tmp_path).returncode == 1
