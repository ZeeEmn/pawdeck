"""Reaching this PC when it sleeps or when you're away: finds out what this PC can do. It changes nothing."""
import ctypes
import ipaddress
import json
import os
import subprocess
import uuid
import winreg
from pathlib import Path

import psutil

ADAPTERS = "{4d36e972-e325-11ce-bfc1-08002be10318}"  # how Windows calls the group of network adapters
TAILNET = [ipaddress.ip_network("100.64.0.0/10"), ipaddress.ip_network("fd7a:115c:a1e0::/48")]
WIFI = 9


def run(*command):
    return subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=6,
                          creationflags=subprocess.CREATE_NO_WINDOW).stdout


def from_tailnet(address):
    """Whether a visitor came in through Tailscale."""
    try:
        address = ipaddress.ip_address(str(address).split("%")[0])
    except ValueError:
        return False
    address = getattr(address, "ipv4_mapped", None) or address
    return any(address in network for network in TAILNET)


def adapter_settings(name):
    """What the driver of a network adapter is set to, found by the name Windows shows for it."""
    with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE, rf"SYSTEM\CurrentControlSet\Control\Class\{ADAPTERS}") as group:
        for number in range(winreg.QueryInfoKey(group)[0]):
            try:
                with winreg.OpenKey(group, winreg.EnumKey(group, number)) as key:
                    values = {winreg.EnumValue(key, i)[0]: winreg.EnumValue(key, i)[1] for i in range(winreg.QueryInfoKey(key)[1])}
                with winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                    rf"SYSTEM\CurrentControlSet\Control\Network\{ADAPTERS}\{values['NetCfgInstanceId']}\Connection") as key:
                    if winreg.QueryValueEx(key, "Name")[0] == name:
                        return values
            except (OSError, KeyError):
                continue
    return {}


def wake_up(ip):
    """Whether a network signal can wake this PC, and what an app needs to send one."""
    for name, addresses in psutil.net_if_addrs().items():
        mine = next((item for item in addresses if item.address == ip), None)
        card = next((item.address for item in addresses if item.family == psutil.AF_LINK), "")
        if not mine or not card:
            continue
        settings = adapter_settings(name)
        if settings.get("*PhysicalMediaType") == WIFI:
            problem = "This PC is on Wi-Fi, and most PCs only wake through a network cable."
        elif str(settings.get("*WakeOnMagicPacket")) != "1":
            problem = "Turn on \"Wake on Magic Packet\" for your network card in Device Manager, under Advanced."
        elif settings.get("DriverDesc", "?") not in run("powercfg", "/devicequery", "wake_armed"):
            problem = "In Device Manager, open your network card, then Power Management, and allow it to wake the computer."
        else:
            problem = ""
        broadcast = str(ipaddress.ip_network(f"{ip}/{mine.netmask}", strict=False).broadcast_address)
        return {"mac": card.replace("-", ":"), "broadcast": broadcast, "problem": problem}
    return {"mac": "", "broadcast": "", "problem": "This PC isn't connected to a network."}


def tailscale():
    """"missing", "off", or "ready" with this PC's address in your private network."""
    program = Path(os.environ.get("ProgramFiles", r"C:\Program Files"), "Tailscale", "tailscale.exe")
    if not program.exists():
        return {"state": "missing", "ip": ""}
    try:
        status = json.loads(run(str(program), "status", "--json"))
        ip = next(ip for ip in status["Self"]["TailscaleIPs"] if ":" not in ip)
        return {"state": "ready" if status["BackendState"] == "Running" else "off", "ip": ip}
    except (OSError, ValueError, KeyError, TypeError, StopIteration, subprocess.SubprocessError):
        return {"state": "off", "ip": ""}


def sleeps_after():
    """Minutes until this PC goes to sleep by itself while plugged in. 0 is never, None is unknown."""
    guid = lambda text: ctypes.create_string_buffer(uuid.UUID(text).bytes_le, 16)
    power, scheme, seconds = ctypes.WinDLL("powrprof"), ctypes.c_void_p(), ctypes.c_uint32()
    if power.PowerGetActiveScheme(None, ctypes.byref(scheme)):
        return None
    failed = power.PowerReadACValueIndex(None, scheme, guid("238c9fa8-0aad-41ed-83f4-97be242c8f20"),
                                         guid("29f6c1db-86da-48c5-9fdb-f2b67b1f44da"), ctypes.byref(seconds))
    free = ctypes.WinDLL("kernel32").LocalFree
    free.argtypes = [ctypes.c_void_p]
    free(scheme)
    return None if failed else -(-seconds.value // 60)


def look(ip):
    try:
        wake = wake_up(ip)
    except (OSError, ValueError, subprocess.SubprocessError):
        wake = {"mac": "", "broadcast": "", "problem": "Windows didn't say whether this PC can be woken."}
    return {"wake": wake, "tailscale": tailscale(), "sleeps": sleeps_after()}
