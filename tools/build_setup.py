"""Builds the Windows installer in dist/: the program, its own Python and everything it needs.

    python tools/build_setup.py [NAME]      needs Inno Setup 6, or its ISCC.exe in the ISCC environment variable

A NAME such as "Pawdeck Test" makes a copy that installs next to a real one.
"""
import hashlib
import io
import os
import shutil
import subprocess
import sys
import tempfile
import urllib.request
import zipfile
from pathlib import Path

import build_release

ROOT = build_release.ROOT
DIST = ROOT / "dist"
# From https://www.python.org/ftp/python/3.14.11/windows-3.14.11.json. Change both together.
PYTHON = "https://www.python.org/ftp/python/3.14.11/python-3.14.11-amd64.zip"
PYTHON_SHA256 = "3cc72b5a42e613a1927f9fcf8c595760164fb488ec86db37bda4d6c6f0e75d6e"
UNUSED = ("include", "libs", "Lib/idlelib", "Lib/test", "Lib/turtledemo", "Lib/ensurepip", "Lib/pydoc_data")
# The only places it looks, so packages of another Python on the PC never get in. ".." is the program itself.
SEARCH = "Lib\nDLLs\nLib/site-packages\n..\n"


def get_python():
    kept = DIST / Path(PYTHON).name
    if not kept.exists():
        with urllib.request.urlopen(PYTHON, timeout=120) as answer:
            kept.write_bytes(answer.read())
    data = kept.read_bytes()
    if hashlib.sha256(data).hexdigest() != PYTHON_SHA256:
        kept.unlink()
        sys.exit("The Python that was downloaded isn't the one we expect.")
    return data


def lay_out(inside):
    python = inside / "python"
    with zipfile.ZipFile(io.BytesIO(get_python())) as archive:
        archive.extractall(python)
    for name in UNUSED:
        shutil.rmtree(python / name, ignore_errors=True)
    with zipfile.ZipFile(io.BytesIO(build_release.pack())) as archive:
        archive.extractall(inside)
    (python / "python314._pth").write_text(SEARCH, encoding="utf-8")
    subprocess.run([python / "python.exe", "-m", "pip", "install", "-q", "--disable-pip-version-check", "--no-warn-script-location",
                    "--only-binary=:all:", "-r", inside / "requirements.txt"], check=True)
    shutil.rmtree(python / "Scripts", ignore_errors=True)  # these would only work on the PC that built them
    shutil.rmtree(python / "Lib/site-packages/comtypes/test")


def find_inno():
    places = [os.environ.get("ISCC", ""), Path(os.environ["ProgramFiles(x86)"], "Inno Setup 6/ISCC.exe")]
    for place in places:
        if place and Path(place).is_file():
            return place
    sys.exit("Inno Setup 6 is missing. Get it from jrsoftware.org, or set ISCC to its ISCC.exe.")


def main():
    from version import VERSION
    name, inno = sys.argv[1] if len(sys.argv) > 1 else "Pawdeck", find_inno()
    DIST.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="pd") as inside:  # a short path, because Windows trips over long ones
        lay_out(Path(inside))
        subprocess.run([inno, "/Q", f"/DVersion={VERSION}", f"/DName={name}", f"/DInside={inside}", ROOT / "tools/setup.iss"], check=True)
    made = DIST / f"{name.replace(' ', '-')}-Setup.exe"
    print(f"Built {made.name}: {made.stat().st_size / 1e6:.0f} MB")


if __name__ == "__main__":
    main()
