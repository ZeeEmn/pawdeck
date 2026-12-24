"""Tells the panel what Claude is doing. Claude Code runs this by itself (see README).

It passes on what happened and the chat's name, never your prompt or Claude's answer.
"""
import json
import re
import sys
import urllib.request
from pathlib import Path, PureWindowsPath


def chat_name(hook):
    """The name shown in Claude's list of chats. A new chat has none yet, so use its folder's name."""
    try:
        lines = Path(hook["transcript_path"]).read_bytes()
        for kind, key in ((b"custom-title", "customTitle"), (b"ai-title", "aiTitle")):
            found = lines.rfind(b'"type":"' + kind + b'"')
            if found >= 0:
                start, end = lines.rfind(b"\n", 0, found) + 1, lines.find(b"\n", found)
                title = json.loads(lines[start:end if end >= 0 else None]).get(key)
                if title:
                    return title
    except (OSError, KeyError, ValueError, AttributeError):
        pass
    folder = PureWindowsPath(hook.get("cwd", "")).name
    return "New chat" if not folder or re.match(r"scratch-\d", folder) else folder


try:
    hook = json.load(sys.stdin)
    event = {"event": hook["hook_event_name"], "session": hook["session_id"],
             "project": chat_name(hook), "kind": hook.get("notification_type", "")}
    urllib.request.urlopen(urllib.request.Request(
        "http://127.0.0.1:8765/claude", data=json.dumps(event).encode(),
        headers={"Content-Type": "application/json", "X-Pawdeck": "1"}), timeout=3).close()
except Exception:
    pass  # the panel isn't running, and that must never bother Claude
