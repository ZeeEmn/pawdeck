"""Measures how fast the panel is and what it costs this PC:  python tools/benchmark.py"""
import asyncio
import hashlib
import json
import os
import statistics
import subprocess
import sys
import tempfile
import time
from pathlib import Path

import aiohttp
import psutil

ROOT, PORT, TOKEN = Path(__file__).resolve().parents[1] / "pawdeck", 8795, "benchmark"
URL, LOGIN = f"http://127.0.0.1:{PORT}", {"Authorization": f"Bearer {TOKEN}"}


def cost(process, seconds):
    """Processor use as a share of the whole PC, and memory, for the panel and everything it started."""
    family = [process, *process.children(recursive=True)]
    used = lambda: sum(sum(item.cpu_times()[:2]) for item in family if item.is_running())
    before, began = used(), time.time()
    time.sleep(seconds)
    memory = sum(item.memory_info().rss for item in family if item.is_running())
    return (used() - before) / (time.time() - began) / psutil.cpu_count() * 100, memory / 1024 ** 2


async def main():
    data = Path(tempfile.mkdtemp())
    (data / "paired.json").write_text(json.dumps([hashlib.sha256(TOKEN.encode()).hexdigest()]))
    began = time.time()
    server = psutil.Popen([sys.executable, ROOT / "server.py", "--quiet"], cwd=ROOT, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                          env={**os.environ, "PAWDECK_DATA": str(data), "PAWDECK_PORT": str(PORT)})
    async with aiohttp.ClientSession() as session:
        while True:
            try:
                async with session.get(URL):
                    break
            except aiohttp.ClientError:
                await asyncio.sleep(0.05)
        print(f"Start to first page       {time.time() - began:6.1f} s")
        size, times = 0, []
        for _ in range(30):
            began, size = time.perf_counter(), 0
            for part in ("/", "/pets.js", "/look.js", "/widgets.js", "/widgets.css"):
                async with session.get(URL + part, headers={"Accept-Encoding": "gzip"}) as answer:
                    size += int(answer.headers["Content-Length"])
                    await answer.read()
            times.append((time.perf_counter() - began) * 1000)
        print(f"Whole page                {size / 1024:6.0f} KB in {statistics.median(times):.0f} ms")
        await asyncio.sleep(4)
        processor, memory = await asyncio.to_thread(cost, server, 12)
        print(f"Nobody connected          {processor:6.2f} % CPU, {memory:.0f} MB memory")

        async with session.ws_connect(URL.replace("http", "ws") + "/ws") as phone:
            await phone.send_json({"token": TOKEN})
            got, trips, waiting = [0], [], {}

            async def listen():
                async for message in phone:
                    got[0] += len(message.data)
                    note = json.loads(message.data).get("shared", {}).get("note")
                    if note in waiting:
                        trips.append((time.perf_counter() - waiting.pop(note)) * 1000)
            listener = asyncio.create_task(listen())
            await asyncio.sleep(4)
            got[0] = 0
            processor, memory = await asyncio.to_thread(cost, server, 15)
            print(f"One device connected      {processor:6.2f} % CPU, {memory:.0f} MB memory")
            print(f"Live updates              {got[0] / 15 / 1024:6.1f} KB a second")
            for number in range(100):
                waiting[str(number)] = time.perf_counter()
                await phone.send_json({"type": "note", "text": str(number)})
                await asyncio.sleep(0.02)
            await asyncio.sleep(0.5)
            print(f"Tap to answer             {statistics.median(trips):6.1f} ms, slowest of 100: {max(trips):.0f} ms")
            listener.cancel()
        async with session.post(URL + "/screen", headers=LOGIN) as answer:
            began, status = time.perf_counter(), answer.status
        times = []
        for _ in range(5):
            began = time.perf_counter()
            async with session.post(URL + "/screen", headers=LOGIN) as answer:
                await answer.read()
            times.append((time.perf_counter() - began) * 1000)
        print(f"Picture of the screen     {statistics.median(times):6.0f} ms" if status == 200 else "Picture of the screen     not possible here")
        async with session.post(URL + "/quit", json={}, headers={"X-Pawdeck": "1"}):
            pass
    server.wait(15)


asyncio.run(main())
