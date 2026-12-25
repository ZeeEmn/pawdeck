"""Finds, checks and installs new versions from the project's GitHub releases.

An update is code that will run on this PC, so it is only accepted when it carries the maker's signature.
"""
import io
import json
import re
import secrets
import time
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path, PurePosixPath

import aiohttp
from cryptography.exceptions import InvalidSignature
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

import paths
from version import VERSION

REPO = "ZeeEmn/pawdeck"  # "owner/name" on GitHub
PUBLIC_KEY = "12f4ccd8a2ec00f9473b77de8664fe82566a2c8942c27a744412136a71b88650"  # filled in by tools/make_key.py; the private half never goes into the project
API = "https://api.github.com/repos/{}/releases/latest"
NAME = "pawdeck.zip"
MAX_SIZE = 60_000_000
SIGNED = b"pawdeck update 1\n"  # so a signature can't be reused for something else
FOLDER = paths.DATA / "updates"


def numbers(version):
    match = re.fullmatch(r"v?(\d{1,4})\.(\d{1,4})\.(\d{1,4})", version.strip())
    if not match:
        raise ValueError(f"not a version: {version[:40]}")
    return tuple(int(part) for part in match.groups())


def why_not():
    """Why updating isn't possible here, or an empty string."""
    if (paths.PROGRAM / ".git").exists() or (paths.PROGRAM.parent / "tools/build_release.py").exists():
        return "This is a copy for developing, so update it with git."
    if not REPO or not PUBLIC_KEY:
        return "This copy wasn't made from a release."
    return ""


async def find():
    """The newest release if it's newer than this one: {"version", "notes", "links"}, otherwise None."""
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=20)) as session:
        async with session.get(API.format(REPO), headers={"Accept": "application/vnd.github+json", "User-Agent": "pawdeck"}) as answer:
            if answer.status == 404:
                return None  # nothing has been released yet
            answer.raise_for_status()
            release = await answer.json()
    if numbers(release["tag_name"]) <= numbers(VERSION):
        return None
    links = {asset["name"]: asset["browser_download_url"] for asset in release["assets"]}
    if NAME not in links or NAME + ".sig" not in links:
        return None  # still being put together
    return {"version": release["tag_name"].lstrip("v"), "notes": str(release.get("body") or "")[:3000], "links": links}


async def fetch(session, link, most):
    async with session.get(link) as answer:
        answer.raise_for_status()
        data = bytearray()
        async for chunk in answer.content.iter_chunked(1 << 16):
            data += chunk
            if len(data) > most:
                raise ValueError("the download is too big")
        return bytes(data)


def check_signature(package, signature):
    try:
        Ed25519PublicKey.from_public_bytes(bytes.fromhex(PUBLIC_KEY)).verify(signature, SIGNED + package)
    except (InvalidSignature, ValueError):
        raise ValueError("the update isn't signed by the maker of this panel") from None


def unpack(package, version):
    """Check everything about the package before writing any of it, then unpack it next to your data."""
    with zipfile.ZipFile(io.BytesIO(package)) as archive:
        files = [item for item in archive.infolist() if not item.is_dir()]
        for item in files:
            place = PurePosixPath(item.filename)
            if place.is_absolute() or ".." in place.parts or re.search(r'[\\:*?"<>|]', item.filename) or len(place.parts) > 3:
                raise ValueError(f"unexpected file in the update: {item.filename[:60]}")
        if len(files) > 500 or sum(item.file_size for item in files) > MAX_SIZE * 3:
            raise ValueError("the update is too big")
        inside = re.search(r'VERSION = "([\d.]+)"', archive.read("version.py").decode())
        # Checking the version inside the signed package stops someone passing off an old release as new.
        if not inside or inside[1] != version or numbers(version) <= numbers(VERSION):
            raise ValueError("the update isn't the version it says it is")
        for old in FOLDER.glob("new*"):  # left behind when the PC was switched off during an update
            if time.time() - old.stat().st_mtime > 3600:
                shutil.rmtree(old, ignore_errors=True)
        new = FOLDER / f"new-{secrets.token_hex(4)}"  # its own folder, because the last update may still be tidying up
        shutil.rmtree(new, ignore_errors=True)
        new.mkdir(parents=True)
        for item in files:
            target = new.joinpath(*PurePosixPath(item.filename).parts)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(archive.read(item))
    return new


async def download(update):
    async with aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=300)) as session:
        package = await fetch(session, update["links"][NAME], MAX_SIZE)
        signature = await fetch(session, update["links"][NAME + ".sig"], 1000)
    check_signature(package, signature)
    return unpack(package, update["version"])


def hand_over(new, version, pid):
    """Start the helper that swaps the files once this panel has stopped."""
    helper = FOLDER / "update_helper.py"
    shutil.copy(paths.PROGRAM / "update_helper.py", helper)  # the one we have, not the one just downloaded
    python = Path(sys.executable).with_name("pythonw.exe")
    subprocess.Popen([python, helper, paths.PROGRAM, new, version, str(pid), str(paths.PORT)], cwd=FOLDER, close_fds=True,
                     creationflags=subprocess.DETACHED_PROCESS | subprocess.CREATE_NEW_PROCESS_GROUP)


def last_result():
    """What the helper wrote after the last update, once: {"ok", "version", "problem"} or None."""
    file = FOLDER / "result.json"
    try:
        result = json.loads(file.read_text(encoding="utf-8"))
        file.unlink()
        return result
    except (OSError, ValueError):
        return None
