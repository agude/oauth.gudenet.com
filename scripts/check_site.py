"""Check the public OAuth client files before and after they are published.

A client file's own address is the identity of the app, and a sign-in fails when the two differ.
Everything in the site directory becomes public, so the check also refuses private keys.
"""

import argparse
import json
import sys
import urllib.error
import urllib.request
from collections.abc import Iterator
from email.message import Message
from pathlib import Path
from typing import IO, Any

ORIGIN = "https://oauth.gudenet.com"
TIMEOUT_SECONDS = 15
# The members of a JSON Web Key that hold private or symmetric key material (RFC 7518).
PRIVATE_KEY_MEMBERS = frozenset({"d", "p", "q", "dp", "dq", "qi", "oth", "k"})


def address_of(path: Path, site: Path) -> str:
    return f"{ORIGIN}/{path.relative_to(site).as_posix()}"


def _find_keys(value: Any) -> Iterator[dict[str, Any]]:
    """Yield every JSON Web Key in `value`, at any depth."""
    if isinstance(value, dict):
        if "kty" in value:
            yield value
        for member in value.values():
            yield from _find_keys(member)
    elif isinstance(value, list):
        for member in value:
            yield from _find_keys(member)


def find_file_faults(path: Path, site: Path) -> list[str]:
    if path.suffix != ".json":
        return ["is not a .json file"]
    try:
        client = json.loads(path.read_text(encoding="utf-8"))
    except ValueError as error:
        return [f"is not valid JSON: {error}"]
    if not isinstance(client, dict):
        return ["is not a JSON object"]

    faults = []
    if client.get("client_id") != address_of(path, site):
        faults.append(f"has a client_id other than its own address, {address_of(path, site)}")
    redirect_uris = client.get("redirect_uris")
    if (
        not isinstance(redirect_uris, list)
        or not redirect_uris
        or not all(isinstance(uri, str) and uri.startswith("https://") for uri in redirect_uris)
    ):
        faults.append("needs redirect_uris, all of them https addresses")
    if client.get("dpop_bound_access_tokens") is not True:
        faults.append("needs dpop_bound_access_tokens set to true, which Bluesky requires")
    if any(PRIVATE_KEY_MEMBERS & key.keys() for key in _find_keys(client)):
        faults.append("HAS A PRIVATE KEY. Do not commit it, and replace the key if you did")
    return faults


class _RefuseRedirects(urllib.request.HTTPRedirectHandler):
    def redirect_request(
        self,
        req: urllib.request.Request,
        fp: IO[bytes],
        code: int,
        msg: str,
        headers: Message,
        newurl: str,
    ) -> None:
        """Return None, so that the opener reports the redirect as an HTTPError."""


def find_live_faults(path: Path, site: Path) -> list[str]:
    """Return how the published copy differs from what Bluesky needs and from `path`."""
    opener = urllib.request.build_opener(_RefuseRedirects)
    try:
        with opener.open(address_of(path, site), timeout=TIMEOUT_SECONDS) as response:
            status = response.status
            content_type = response.headers.get_content_type()
            body = response.read()
    except urllib.error.HTTPError as error:
        return [f"answers with the status {error.code}, not 200"]
    except OSError as error:
        return [f"cannot be fetched: {error}"]

    faults = []
    if status != 200:
        faults.append(f"answers with the status {status}, not 200")
    if content_type != "application/json":
        faults.append(f"has the type {content_type}, not application/json")
    if body != path.read_bytes():
        faults.append("differs from the file in this repository")
    return faults


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("site", type=Path, help="the directory that is published")
    parser.add_argument("--live", action="store_true", help="also fetch the published files")
    arguments = parser.parse_args()

    site: Path = arguments.site
    paths = sorted(path for path in site.rglob("*") if not path.is_dir())
    if not paths:
        print(f"check-site: no files in {site}", file=sys.stderr)
        return 1

    has_faults = False
    for path in paths:
        faults = find_file_faults(path, site)
        if arguments.live:
            faults += [f"(live) {fault}" for fault in find_live_faults(path, site)]
        for fault in faults:
            print(f"check-site: {path} {fault}", file=sys.stderr)
        has_faults = has_faults or bool(faults)
    if has_faults:
        return 1
    print(f"check-site: {len(paths)} files are correct{' and live' if arguments.live else ''}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
