"""Passes on Discord notifications that Windows shows, by default only the ones that mention you.

It looks at Discord's notifications and skips every other app's without reading them.
"""
import re


def names_from(text):
    return [name.strip().lstrip("@").lower() for name in text.split(",") if name.strip(" @")]


def is_mention(body, names):
    """Whether a message says @you, @everyone or @here. Without names, any @someone counts."""
    body = body.lower()
    if re.search(r"(?<!\w)@(everyone|here)\b", body):
        return True
    if names:
        return any(re.search(rf"(?<!\w)@{re.escape(name)}(?!\w)", body) for name in names)
    return bool(re.search(r"(?<!\w)@\w", body))


def wanted(lines, who, names):
    """lines is what the notification says: who it's from (and where), then the message."""
    if not lines:
        return False
    if who == "all" or is_mention(" ".join(lines[1:]), names):
        return True
    return who == "direct" and "#" not in lines[0]  # messages in servers name their #channel


def to_alert(lines, hide):
    sender, body = lines[0][:80], " ".join(lines[1:])[:200]
    if hide:
        return {"kind": "discord", "title": "Discord mention", "name": "", "detail": "Open Discord to read it"}
    return {"kind": "discord", "title": "Discord mention", "name": sender, "detail": body}


class DiscordWatcher:
    def __init__(self):
        self.seen = None  # notifications that were already there; None until the first look

    async def allowed(self):
        from winrt.windows.ui.notifications.management import UserNotificationListener
        return int(await UserNotificationListener.current.request_access_async()) == 1

    async def read(self):
        """The text of every new Discord notification since last time."""
        from winrt.windows.ui.notifications import KnownNotificationBindings, NotificationKinds
        from winrt.windows.ui.notifications.management import UserNotificationListener
        found, now = [], set()
        for item in await UserNotificationListener.current.get_notifications_async(NotificationKinds.TOAST):
            now.add(item.id)
            if self.seen is None or item.id in self.seen:
                continue
            try:
                app = f"{item.app_info.app_user_model_id} {item.app_info.display_info.display_name}".lower()
                if "discord" not in app:
                    continue
                words = item.notification.visual.get_binding(KnownNotificationBindings.toast_generic)
                found.append([text.text.strip() for text in words.get_text_elements() if text.text.strip()])
            except (OSError, AttributeError):
                continue  # Windows doesn't say which app it's from
        self.seen = now
        return found
