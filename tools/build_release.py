"""Packs a release into dist/ and signs it. GitHub runs this when you push a version tag.

    python tools/build_release.py            needs the SIGNING_KEY environment variable
"""
import io
import os
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
KINDS = {".py", ".js", ".css", ".html", ".json", ".png", ".ico", ".bat", ".txt", ".md"}
PRIVATE = {"settings.json", "shortcuts.json", "shared.json", "paired.json", "connections.json"}  # someone's own files, never packed


def release_files(root=ROOT):
    top = [path for path in root.iterdir() if path.is_file() and (path.suffix in KINDS or path.name == "LICENSE")
           and path.name not in PRIVATE | {"files.txt"}]
    return sorted(top + [path for path in (root / "defaults").rglob("*") if path.is_file()])


def pack(root=ROOT):
    names = [path.relative_to(root).as_posix() for path in release_files(root)]
    data = io.BytesIO()
    with zipfile.ZipFile(data, "w", zipfile.ZIP_DEFLATED, compresslevel=9) as archive:
        contents = {name: (root / name).read_bytes() for name in names} | {"files.txt": "\n".join([*names, "files.txt"]).encode()}
        for name, content in contents.items():
            item = zipfile.ZipInfo(name, (2020, 1, 1, 0, 0, 0))  # fixed dates, so the same code always gives the same file
            item.compress_type = zipfile.ZIP_DEFLATED
            archive.writestr(item, content)
    return data.getvalue()


def main():
    from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

    import updates
    from version import VERSION
    tag = os.environ.get("GITHUB_REF_NAME", "")
    if tag.startswith("v") and tag != f"v{VERSION}":
        sys.exit(f"The tag is {tag}, but version.py says {VERSION}. Make them match.")
    if not updates.REPO or not updates.PUBLIC_KEY:
        sys.exit("Fill in REPO in updates.py and run tools/make_key.py first.")
    key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(os.environ["SIGNING_KEY"].strip()))
    package = pack()
    signature = key.sign(updates.SIGNED + package)
    updates.check_signature(package, signature)  # stops here if the key doesn't belong to the one in updates.py
    out = ROOT / "dist"
    out.mkdir(exist_ok=True)
    (out / updates.NAME).write_bytes(package)
    (out / (updates.NAME + ".sig")).write_bytes(signature)
    print(f"Packed and signed version {VERSION}: {len(package) / 1024:.0f} KB, {len(release_files())} files")


if __name__ == "__main__":
    main()
