"""Packs a release into dist/ and signs it. GitHub runs this when you push a version tag.

    python tools/build_release.py            needs the SIGNING_KEY environment variable
"""
import io
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PROGRAM = ROOT / "pawdeck"
PAPERS = {"README.md", "LICENSE", "CHANGELOG.md", "SECURITY.md"}
sys.path.insert(0, str(PROGRAM))
KINDS = {".py", ".js", ".css", ".html", ".json", ".png", ".ico", ".bat", ".txt", ".md"}
PRIVATE = {"settings.json", "shortcuts.json", "shared.json", "paired.json", "connections.json"}  # someone's own files, never packed


def release_files(program=PROGRAM):
    """What goes into a release: its name there -> the file. The program sits at the top, next to the papers about it."""
    files = [path for path in program.iterdir() if path.is_file() and (path.suffix in KINDS or path.name in PAPERS)
             and path.name not in PRIVATE | {"files.txt"}]
    files += [path for path in (program / "defaults").rglob("*") if path.is_file()]
    found = {path.relative_to(program).as_posix(): path for path in files}
    if program == PROGRAM:
        found |= {name: ROOT / name for name in PAPERS}
    return dict(sorted(found.items(), key=lambda item: item[0].lower()))


def pack(program=PROGRAM):
    files = release_files(program)
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        contents = {name: path.read_bytes() for name, path in files.items()} | {"files.txt": "\n".join([*files, "files.txt"]).encode()}
        for name, content in contents.items():
            item = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))  # fixed dates, so the same code always gives the same file
            item.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(item, content)
    return data.getvalue()


def stop(why):
    """Say what's wrong, also on the run's page on GitHub. Never shows the key itself."""
    sys.exit(f"::error::{why}" if "GITHUB_ACTIONS" in os.environ else why)


def main():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    import updates
    from version import VERSION
    tag = os.environ.get("GITHUB_REF_NAME", "")
    if tag.startswith("v") and tag != f"v{VERSION}":
        sys.exit(f"The tag is {tag}, but version.py says {VERSION}. Make them match.")
    if not updates.REPO or not updates.PUBLIC_KEY:
        sys.exit("Fill in REPO in updates.py and run tools/make_key.py first.")
    secret = "".join(os.environ.get("SIGNING_KEY", "").split())
    if not secret:
        stop("The secret SIGNING_KEY is missing or empty on GitHub.")
    try:
        key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(secret))
    except ValueError:
        stop(f"SIGNING_KEY isn't a signing key. It has {len(secret)} characters, but should have 64, only 0-9 and a-f.")
    package = pack()
    signature = key.sign(updates.SIGNED + package)
    try:
        updates.check_signature(package, signature)
    except ValueError:
        stop("SIGNING_KEY is a real key, but not the one that belongs to PUBLIC_KEY in updates.py.")
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    (out / updates.NAME).write_bytes(package)
    (out / (updates.NAME + ".sig")).write_bytes(signature)
    print(f"Packed and signed version {VERSION}: {len(package) / 1024:.0f} KB, {len(release_files())} files")


if __name__ == "__main__":
    main()
