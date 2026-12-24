# Security

The panel can control a PC, so please report problems privately: on GitHub, open the **Security** tab and choose **Report a vulnerability**.

## What protects you
- A device needs the PIN from the PC once, then gets its own long secret, kept in the page and in a cookie that scripts and other sites can't use. Five wrong PINs lock logins for a minute.
- The backup password is off until you set one. It only works through Tailscale while **Away from home** is on, only a slow, salted fingerprint of it is saved, and five wrong tries lock it for 5 minutes.
- Only the PC itself can see the PIN, change connections, update or stop the panel.
- Updates are only installed when they carry the maker's signature. If a new version doesn't start, the old one comes back.
- File links are secret and stop working 10 minutes after they were last used. File names are cleaned, and web pages are never opened from the panel's address.

## What it doesn't protect against
- **Traffic on your network isn't encrypted.** Someone on the same Wi-Fi who can record traffic could read it, including a device's secret. Use it on a network you trust. Through Tailscale it is encrypted, and Pawdeck only answers there while **Away from home** is on.
- Anyone with a logged-in device can fully control the PC. Delete `paired.json` in the settings folder and restart to log every device out.
- Switched on by choice: wrist alerts go through ntfy.sh, and the daily update check asks GitHub.

## Known reports in libraries
- Pillow, CVE-2026-137940: a crash in ImageMath with crafted pictures. The panel doesn't use ImageMath or open pictures from others.
