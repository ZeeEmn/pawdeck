"""Alerts on the Apple Watch, sent through ntfy (https://ntfy.sh), a free notification service.

Everything sent here leaves your network, so by default it only says what kind of thing happened.
"""
import asyncio
import logging
import secrets

import aiohttp

SERVER = "https://ntfy.sh"
PLAIN = {"Discord mention", "Render finished", "Download finished", "Claude finished", "Claude needs you", "Time's up", "Alarm"}
one_at_a_time = asyncio.Lock()  # so alerts arrive in the order they happened
ALPHABET = "abcdefghjkmnpqrstuvwxyz23456789"


def new_topic():
    """The topic works like a password: anyone who knows it can read the alerts."""
    return "desk-" + "".join(secrets.choice(ALPHABET) for _ in range(20))


def message_for(alert, with_names):
    title = alert["title"]
    if with_names:
        return {"title": title, "message": ". ".join(part for part in (alert.get("name"), alert.get("detail")) if part) or "From your PC"}
    return {"title": title if title in PLAIN else "Alert from your PC", "message": "From your PC"}


async def send(topic, alert, with_names=False, server=SERVER):
    """Returns whether the service took it."""
    urgent = alert["title"] in ("Claude needs you", "Time's up", "Alarm")
    body = {"topic": topic, "priority": 4 if urgent else 3, **message_for(alert, with_names)}
    try:
        async with one_at_a_time, aiohttp.ClientSession(timeout=aiohttp.ClientTimeout(total=10)) as session:
            async with session.post(server, json=body) as answer:
                if answer.status == 200:
                    return True
                logging.warning("ntfy said %s", answer.status)
    except (aiohttp.ClientError, TimeoutError, OSError) as error:
        logging.warning("Couldn't reach ntfy: %s", error)
    return False
