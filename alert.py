"""Light up the panel from any script or command:  python alert.py "Backup finished" """
import json
import sys
import urllib.request

if len(sys.argv) < 2:
    sys.exit('Usage: python alert.py "Title" "Optional details"')
request = urllib.request.Request(
    "http://127.0.0.1:8765/alert",
    data=json.dumps({"title": sys.argv[1], "detail": " ".join(sys.argv[2:])}).encode(),
    headers={"Content-Type": "application/json", "X-Pawdeck": "1"})
try:
    urllib.request.urlopen(request, timeout=5).close()
except OSError as error:
    sys.exit(f"Couldn't reach the panel. Is it running? ({error})")
