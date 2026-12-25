<p align="center"><img src="pawdeck/icon.png" width="96" alt="Pawdeck icon"></p>

<h1 align="center">Pawdeck</h1>

<p align="center">
  <b>Turn an old iPad or iPhone into a control panel for your Windows PC.</b><br>
  Music, open apps, trackpad, files, alerts and PC stats over your own Wi-Fi.<br>
  No app to install on the iPad, no account, and tiny pets living on your widgets.
</p>

<p align="center">
  <a href="https://github.com/ZeeEmn/pawdeck/releases/latest"><b>Download for Windows</b></a> ·
  <a href="#quick-start"><b>Quick start</b></a> ·
  <a href="docs/pawdeck.mp4"><b>Video</b></a> ·
  <a href="#what-it-does"><b>What it does</b></a> ·
  <a href="#use-it-away-from-home"><b>Away from home</b></a> ·
  <a href="#questions-and-fixes"><b>Questions and fixes</b></a>
</p>

<p align="center">
  <a href="https://github.com/ZeeEmn/pawdeck/actions/workflows/test.yml"><img src="https://img.shields.io/github/actions/workflow/status/ZeeEmn/pawdeck/test.yml?branch=main&label=tests" alt="Tests"></a>
  <a href="https://github.com/ZeeEmn/pawdeck/releases/latest"><img src="https://img.shields.io/github/v/release/ZeeEmn/pawdeck?label=release&color=ff9147" alt="Newest release"></a>
  <img src="https://img.shields.io/badge/PC-Windows_10_·_11-0078d4" alt="Windows 10 and 11">
  <img src="https://img.shields.io/badge/iPad_·_iPhone-iOS_16.2+-555" alt="iOS and iPadOS 16.2 or newer">
  <img src="https://img.shields.io/badge/Python-3.14-3776ab" alt="Python 3.14">
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-2ea44f" alt="MIT license"></a>
</p>

<p align="center"><img src="docs/hero.webp" alt="Pawdeck on an iPad and iPhones, with a capybara, a cat, a penguin, a frog and an axolotl sitting on top"></p>
<p align="center"><sub>The real interface, with sample data.</sub></p>

Pawdeck is a small program for your PC. It shows a QR code, you scan it with an iPad or iPhone, and the panel opens in Safari. Tap something on the panel and it happens on the PC. When something happens on the PC, every connected device shows it: pause a song, move an alarm or finish a render, and they all stay the same.

## What it does

<table>
<tr>
<td width="300" align="center"><a href="docs/pawdeck.mp4"><img src="docs/preview.webp" width="270" alt="A dusty tablet comes out of a drawer and turns into a Pawdeck panel"></a><br><sub><a href="docs/pawdeck.mp4">Watch it with sound</a></sub></td>
<td valign="top">

**Music:** song, album art, controls and volume. The panel takes on the colors of the album.

**Open apps:** finds what's open on your PC by itself. Switch to an app, minimize or close it, and change its volume.

**Trackpad:** move, click, scroll and drag on your PC, with a keyboard for typing.

**Files both ways:** photos, videos, text and links. Watch a video right in the panel, or save it.

**Alerts:** a card pops up when a render or download finishes, or when someone mentions you on Discord.

**PC stats:** processor, NVIDIA graphics, memory, disk, network and the busiest apps.

**14 themes:** plus liquid glass, your own photo, colors, fonts and sizes.

**Pets:** eight kinds. They walk, nap and jump from widget to widget.

</td>
</tr>
</table>

<p align="center"><img src="docs/iphone.webp" alt="The Home, Apps, Share and Pets tabs on an iPhone"></p>

<details>
<summary><b>Every widget, tab by tab</b></summary>

| Tab | Widgets |
|---|---|
| **Home** | Clock, now playing, timer, alarms, alerts |
| **Control** | Trackpad and keyboard, shortcut buttons, a volume slider for each app, microphone mute, a picture of your PC's screen |
| **Share** | Files, photos, text and links, and a note shared by all your devices |
| **Apps** | Everything that's open, with buttons for the app you pick |
| **PC** | CPU, GPU, memory, disk, network, busiest apps |
| **Pets** | Up to six cats, capybaras, dogs, bunnies, frogs, penguins, ducks and axolotls |

You can move any widget to any tab, and each device keeps its own layout.

These apps come with shortcut buttons: Premiere Pro, After Effects, Photoshop, Discord, Slack, Spotify, VLC, Chrome, Edge, Firefox, Brave, Opera, VS Code, Claude, Word, Excel, PowerPoint, Notepad and File Explorer. Many of them can also have a widget of their own.

</details>

## Quick start

**You need**
- A PC with Windows 10 or 11, 64-bit
- An iPad or iPhone with iOS or iPadOS 16.2 or newer, which includes many older ones like the 2017 iPad and the iPhone 8
- Both on the same Wi-Fi or home network

**Set it up**
1. Download **Pawdeck-Setup.exe** from the [newest release](https://github.com/ZeeEmn/pawdeck/releases/latest) and open it. Everything it needs is included.
2. Click **Install**, then **Finish**. Pawdeck opens with a QR code. It also starts with Windows from then on, unless you untick that. For use away from home, tick Tailscale too.
3. If Windows Firewall asks about Python, allow **private networks**. Pawdeck runs on Python.
4. Scan the QR code with the camera of your iPad or iPhone. That's it.

**Windows says it protected your PC?** Windows shows this for new programs that few people have downloaded yet, and Pawdeck isn't signed with a Windows certificate. If you downloaded it from this page and want to go on, click **More info**, then **Run anyway**. You can also read the code and use the zip below instead.

<details>
<summary><b>Use the zip instead</b></summary>

1. Install [Python 3.14](https://www.python.org/downloads/) or newer.
2. Download **pawdeck.zip** from the [newest release](https://github.com/ZeeEmn/pawdeck/releases/latest) and unzip it into a folder you'll keep.
3. Double-click **start.bat**. The first time, it installs what it needs and puts a **Pawdeck** icon on your desktop.

You can switch to the installer later. Your pets, settings and devices come along.

</details>

**Make it feel like an app:** in Safari, tap **Share**, then **Add to Home Screen**, and open it from there. It asks for the PIN once more, because Apple keeps Home Screen pages separate from Safari. To keep the screen on, set Auto-Lock to Never while you use it.

From then on, double-click the **Pawdeck** icon. It runs in the background and opens the same panel on your PC as a dashboard. That's also where you find the QR code for more devices.

## How it works

```mermaid
flowchart LR
    A["iPad or iPhone at home"] <-->|"your Wi-Fi"| B["Pawdeck on your PC"]
    E["iPad or iPhone away"] <-->|"Tailscale, encrypted"| B
    B <--> C["Windows"]
```

Pawdeck passes your taps on to Windows: music, volume, apps, mouse and files. Your devices talk straight to your PC. There's no Pawdeck account and no server in between. On a desktop PC it used under 1% of the processor and about 130 MB of memory with a device connected.

## Make it yours

- **Arrange:** tap the pencil. Drag a widget by its name to move it, or by its corner to resize it.
- **Style:** tap the gear for themes, glass, colors, fonts, sizes and which alerts pop up. You can send your look to all your devices.
- **Save power:** one switch stops everything that moves on that device, pets included.

<details>
<summary><b>Trackpad gestures</b></summary>

| On the screen | On the PC |
|---|---|
| Slide one finger | Move the cursor |
| Tap | Left click |
| Two-finger tap | Right click |
| Slide two fingers | Scroll |
| Hold still until it turns orange, then slide | Drag |

When the cursor is over a text box on your PC, you can type into it from your iPad.

</details>

<details>
<summary><b>Your own shortcut buttons, app buttons and alert folders</b></summary>

On the PC, open **Settings > Devices > Open the folder with my settings**. Updates never touch these files. Restart Pawdeck after changing them.

**shortcuts.json** holds the shortcut buttons. Each one needs a `name` and one of these:

```json
[
  { "name": "YouTube", "open": "https://youtube.com" },
  { "name": "Task Manager", "keys": ["ctrl", "shift", "esc"] },
  { "name": "Lock PC", "lock": true }
]
```

**settings.json** has:
- `alert_folders`: folders to watch for finished renders and downloads, including the folders directly inside them
- `app_decks`: buttons for more apps, written like the ones in [apps.json](pawdeck/apps.json)
- `home_buttons`: which shortcuts show up in Apple Home
- `open_dashboard`: set it to `false` if the dashboard shouldn't open by itself

**From your own scripts:** `python alert.py "Backup finished"` lights up the panel.

</details>

<details>
<summary><b>Apple Watch, Apple Home and Siri</b></summary>

All of these are off until you switch them on in **Settings** on the PC.

- **Apple Home:** scan a code with the Home app to get volume, microphone, music and your shortcuts on your Watch, iPhone, iPad and Siri. It stays on your own network. Away from home, it needs an Apple TV or HomePod.
- **Alerts on your wrist:** uses the free ntfy app. They go through ntfy.sh, so they only say things like "Render finished" unless you choose to include names. The Watch shows them while your iPhone is locked.
- **Watch shortcuts:** **My PC** shows a menu that comes from your PC, and **Tell my PC** sends what you say to the Share tab. Settings walks you through both. Their links contain a secret and aren't encrypted, so use them on your home Wi-Fi.

</details>

<details>
<summary><b>Discord mentions</b></summary>

Switch it on in **Settings** on the PC and enter your Discord names. Windows then lets Pawdeck see notifications, and it only passes on Discord's, by default just the ones that mention you. Discord has to show a Windows notification for this to work. You can hide who wrote and what they said.

</details>

<details>
<summary><b>Claude Code alerts</b></summary>

The panel can show when Claude Code is working, and light up when a longer prompt finishes or when it needs you. Add this to the `hooks` in `~/.claude/settings.json`, with the path to your Pawdeck folder. This is for the zip. With the installer, the two paths are `C:/Users/YOU/AppData/Local/Programs/Pawdeck/python/python.exe` and `C:/Users/YOU/AppData/Local/Programs/Pawdeck/claude_hook.py`:

```json
{
  "hooks": {
    "UserPromptSubmit": [{ "hooks": [{ "type": "command", "command": "\"C:/Pawdeck/.venv/Scripts/python.exe\" \"C:/Pawdeck/claude_hook.py\"" }] }],
    "Stop": [{ "hooks": [{ "type": "command", "command": "\"C:/Pawdeck/.venv/Scripts/python.exe\" \"C:/Pawdeck/claude_hook.py\"" }] }],
    "Notification": [{ "hooks": [{ "type": "command", "command": "\"C:/Pawdeck/.venv/Scripts/python.exe\" \"C:/Pawdeck/claude_hook.py\"" }] }]
  }
}
```

It passes on the chat's name, never your prompt or the answer.

</details>

## Use it away from home

On the PC, open **Settings > Devices > Reach my PC anytime**. Everything there is off until you switch it on, except **Start with Windows** if you left it ticked in the installer. A **Ready to leave** list tells you what's missing.

- **Start with Windows:** Pawdeck is always running when you're signed in.
- **Away from home:** uses [Tailscale](https://tailscale.com), a private and encrypted network between your own devices, so nothing is opened to the internet.
- **Backup password:** gets you in when your iPhone forgot its login and you can't see the PIN.
- **Wake from sleep:** checks whether your PC can be woken over the network, and gives you what a Wake on LAN app needs. This works on your own Wi-Fi.

| Way to log in | Where it works | When you use it |
|---|---|---|
| QR code or 6-digit PIN | At home | First time on a device |
| Saved login | Wherever that device logged in before | Every time after that, by itself |
| Away from home QR code | Scan it at home, then use it anywhere | Once, with Tailscale on |
| Backup password | Anywhere, through Tailscale | When a device forgot its login |

## Privacy and security

- **Your data stays with you.** Pawdeck has no accounts, ads or tracking. It asks GitHub once a day whether there's a new version, and you can switch that off.
- **Devices need your PIN.** It changes on every start. Five wrong tries lock logins for a minute.
- **Updates are signed.** Pawdeck refuses any update that isn't, and goes back to the old version if a new one doesn't start.
- **At home, traffic isn't encrypted.** Use Pawdeck on a network you trust, and don't type passwords with it. Want encryption at home too? Turn on **Away from home** and connect through the Tailscale address.
- **A connected device can control your whole PC** and take pictures of its screen, so only add devices you trust. To log all of them out, delete `paired.json` in your settings folder and restart.

More in [SECURITY.md](SECURITY.md), including how to report a problem privately.

## Questions and fixes

<details>
<summary><b>The page doesn't load on my iPad</b></summary>

- Check that both are on the same network. Guest Wi-Fi often keeps devices apart.
- In Windows Firewall, allow Python on **private networks**, and check that your home network is set to private.
- Turn off any VPN on the iPad or PC and try again.

</details>

<details>
<summary><b>The cursor doesn't move</b></summary>

Windows ignores it while an app running as administrator is in front. Click on another window first.

</details>

<details>
<summary><b>My iPad doesn't ring or show alerts</b></summary>

iPads and iPhones only do that while the panel is open on the screen. The PC always rings. For alerts on a locked iPhone or your Watch, switch on **Alerts on Apple Watch** in Settings on the PC.

</details>

<details>
<summary><b>Does it work with Android, a Mac or Linux?</b></summary>

The PC side is Windows only. The panel is made for Safari on iPad and iPhone. It may work in an Android browser, but that isn't tested.

</details>

<details>
<summary><b>Where do shared files go?</b></summary>

Into `Downloads\Pawdeck` on your PC. Files you put in that folder show up on your devices too. Removed files go to the Recycle Bin.

</details>

<details>
<summary><b>How do I update or remove it?</b></summary>

**Update:** when there's a new version, **Settings** on the PC shows it. Press **Update now**.

**Remove:** open **Installed apps** (or **Apps & features**) in Windows Settings, find Pawdeck and choose **Uninstall**. It asks whether to keep your pets and settings. If you used the zip, switch off **Start with Windows**, choose **Settings > Devices > Stop the panel**, then delete the Pawdeck folder, the desktop icon and `%APPDATA%\Pawdeck`, which holds your settings.

</details>

## Working on it

Python on the PC, and plain HTML, CSS and JavaScript on the panel, with no build step.

```
python -m pip install -r pawdeck/requirements.txt
python pawdeck/server.py    start it
python tests/run.py         run the tests
python tools/benchmark.py   measure speed
```

<details>
<summary><b>What's in each file</b></summary>

The program is in [pawdeck](pawdeck), the tests are in [tests](tests), and the scripts that measure and release it are in [tools](tools).

| File | What it does |
|---|---|
| `server.py` | Serves the panel, logs devices in, and moves the mouse and presses keys |
| `live.py`, `apps.py` | Music, volumes, graphics card, busy apps and open apps |
| `textbox.py` | Finds the text box under the cursor, without reading what's typed in it |
| `finished.py` | Notices finished files: they stop changing and the app lets go of them |
| `shared.py`, `ring.py` | Alarms, timer and note, and the alarm window on the PC |
| `shelf.py`, `screen.py` | Shared files and pictures of the screen |
| `home.py`, `wrist.py`, `discord.py` | Apple Home, alerts on the Watch, Discord mentions |
| `reach.py` | Waking the PC and Tailscale |
| `updates.py`, `update_helper.py` | Signed updates, and going back if one fails |
| `desktop.py`, `paths.py` | The icon, starting up, and where your files are kept |
| `index.html`, `widgets.js`, `widgets.css` | The panel |
| `look.js`, `pets.js` | Themes and Settings, and the pets with their own little brains |

</details>

Found a bug or have an idea for a pet? [Open an issue](https://github.com/ZeeEmn/pawdeck/issues).

## License

[MIT](LICENSE). App names and logos belong to their owners. This project isn't connected to Apple, Discord, Spotify, Google, Microsoft, Adobe or Anthropic.
