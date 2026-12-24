"""Runs every test at the same time, each with its own empty data folder:  python tests/run.py [--hardware]"""
import os
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
patterns = ["test_*.py"] + (["hardware_*.py"] if "--hardware" in sys.argv else [])
tests = sorted(file for pattern in patterns for file in HERE.glob(pattern)
               if file.stem != "hardware_update" or "PAWDECK_COPY" in os.environ)  # needs a second copy to update


def run(file):
    with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as folder:
        began = time.time()
        env = {**os.environ, "PAWDECK_DATA": folder, "PYTHONIOENCODING": "utf-8", "PYTHONDONTWRITEBYTECODE": "1"}
        try:
            done = subprocess.run([sys.executable, file], env=env, capture_output=True, text=True, encoding="utf-8", timeout=120)
            return file.stem, done.returncode == 0 and "PASS" in done.stdout, time.time() - began, done.stdout + done.stderr
        except subprocess.TimeoutExpired as error:
            return file.stem, False, time.time() - began, f"took too long\n{error.stdout or ''}"


with ThreadPoolExecutor(6) as pool:
    results = list(pool.map(run, tests))
for name, passed, seconds, output in results:
    print(f"{'pass' if passed else 'FAIL'}  {name}  {seconds:.1f} s")
    if not passed:
        print("      " + "\n      ".join(output.strip().splitlines()[-15:]))
        if "GITHUB_ACTIONS" in os.environ:  # show why on the run's summary page
            print(f"::error title={name}::" + "%0A".join(output.strip().splitlines()[-12:]).replace("\r", ""))
failed = [name for name, passed, *_ in results if not passed]
print(f"\n{len(results) - len(failed)} of {len(results)} passed")
sys.exit(bool(failed))
