# Pawdeck

Turn an iPad or iPhone into a widget panel that shows and controls a Windows PC.
Nothing to install on the iPad: scan a QR code and it opens in Safari. Free and open source.

![Pawdeck on an iPad, with pets sitting on the widgets](docs/ipad.webp)

![Home, Apps, Share and Pets on an iPhone](docs/iphone.webp)

**Widgets**
- **Pets:** up to six cats, capybaras, dogs, bunnies, frogs, penguins, ducks and axolotls. Name them and tap to pet them. Each has its own nature: they walk, jump between widgets, nap, visit friends and go and look at whatever is happening. Call them home in Settings, under Pets.
- **Share:** send files, photos, text and links between devices. Files are kept in `Downloads\Pawdeck` on the PC. On the PC you can also drop files anywhere on the dashboard, or put them in that folder.
- **Alarms and timer:** they ring on the PC and every open device. Stop one anywhere and it stops everywhere.
- **Shared note:** type on any device and it shows up on the others. Send it to the PC's clipboard, or paste from there.
- **App widgets:** Claude, Discord, Spotify and others can also get a widget of their own on any tab.
- **Alerts:** a card pops up when a render or download finishes, Claude is done or needs you, or someone mentions you on Discord, each in its own colors
- **Now playing:** song, album art and controls, with the panel tinted to match the art
- **Open apps:** finds the apps that are open on your PC by itself. Switch to them, minimize or close them, set their volume, and use shortcuts for the ones it knows, like Discord, Chrome and Premiere Pro.
- **Mixer:** volume for each app, and a mic mute button
- **PC screen:** take a snapshot of either monitor from your iPhone or iPad and look at it up close. Nothing is saved on the PC.
- **Trackpad:** with a keyboard, and a text field for whatever text box the cursor is over
- **Also:** clock, timer, CPU, GPU (NVIDIA), memory, disk, network, top apps and shortcuts

Widgets are sorted into six tabs: Home, Control, Share, Apps, PC and Pets.

## Start it

You need Windows 10 or 11, [Python 3.14](https://www.python.org/downloads/) and both devices on the same network.

The iPad or iPhone needs iOS or iPadOS 16.2 or newer. That includes many older ones, like the 2017 iPad and the iPhone 8.

1. Download **pawdeck.zip** from the [newest release](https://github.com/ZeeEmn/pawdeck/releases/latest) and unzip it into a folder you'll keep.
2. Double-click `start.bat`. The first run installs what it needs and puts a **Pawdeck** icon on your desktop.
3. If Windows Firewall asks, allow **private networks**.
4. Scan the QR code with your iPad or iPhone camera.

The PIN is only needed once per device.

**Every way to log in**

| Way | Where | When |
|---|---|---|
| Scan the QR code | At home | First time on a device |
| Type the PIN | At home | When you can't scan |
| Saved login | Anywhere the device logged in before | Every time after that, by itself |
| QR code for away from home | Scan it at home, then use it anywhere | Once, with Tailscale on |
| Backup password | Anywhere, through Tailscale | When a device forgot its login while you're out |

The dashboard on the PC logs in by itself.

**From then on**, double-click the Pawdeck icon. It starts without a window and opens the dashboard. Double-clicking it again brings the dashboard back, and updates the panel if its code changed. On the PC, **Settings** has the QR code for adding devices, a switch to start with Windows, and **Stop the panel**.

**On the PC:** the same panel opens in its own window as a dashboard. If you close it, `dashboard.bat` opens it again. To stop it opening by itself, set `open_dashboard` to `false` in `settings.json`.

**Full screen, without the Safari bars:** in Safari, tap Share, then **Add to Home Screen**, and open it from there. It asks for the PIN once more, because Apple keeps Home Screen pages separate from Safari.

To keep the screen on, set Auto-Lock to Never while you use it.

## Make it yours

- Tap the pencil to arrange widgets: drag a name to move one, drag its corner to resize it, or use the buttons, which can also move it to another tab. Each device remembers its own layout.
- Tap the gear next to it (**Settings**) for liquid glass, 14 themes, your own photo, which pop-ups you see, accent color, fonts, sizes, corners, pets and the alarm banner. **Use on all my devices** sends the look to the others.
- **Save power on this device**, in Settings, stops everything that moves, including the pets. Each device has its own switch.
- Your files are in one folder: **Settings > Devices > Open the folder with my settings**. Updates never touch it.
- Edit `shortcuts.json` there to change the shortcut buttons, then restart. Each one needs a `name` and one of:
  - `"open"`: a website, program or file
  - `"keys"`: keys to press together, like `["ctrl", "shift", "esc"]`
  - `"lock": true`: lock the PC

- Edit `settings.json` there to change which folders trigger alerts (`alert_folders`, including their direct subfolders). Add shortcuts for more apps under `app_decks`, written like the ones in `apps.json`. Then restart.
- Light up the panel from any script: `python alert.py "Backup finished"`

## Apple Watch and Siri

Both are off until you switch them on in **Settings** on the PC.

- **Apple Home:** scan the code with the Home app to get volume, microphone, music and buttons for your shortcuts on your Watch, iPhone, iPad and Siri. Choose the buttons with `home_buttons` in `settings.json`, using names from `shortcuts.json`. It works on your own network, without a cloud service. Away from home it needs an Apple TV or HomePod.
- **Alerts on your wrist:** uses the free ntfy app. Alerts go through ntfy.sh, so they only say things like "Render finished" unless you choose to include names. The Watch shows them when your iPhone is locked.

- **Watch shortcuts:** two shortcuts for Apple's Shortcuts app, with steps in Settings. **My PC** shows a menu that comes from the PC, so new actions appear by themselves. **Tell my PC** sends what you say to the Share tab. The links contain a secret and aren't encrypted, so use them on your home Wi-Fi. **Make new links** turns off the old ones.

## Discord mentions

Off until you switch it on in **Settings** on the PC. Windows then lets the panel see its notifications, and it only passes on Discord's, by default just the ones that mention you. Enter your Discord names there so it knows which mentions are yours. Discord has to show a Windows notification for this to work. You can hide who it's from and what it says.

## Claude Code alerts

The panel can show when Claude Code is working, and light up when a prompt that took 10 seconds or more finishes, or when Claude needs you. This uses hooks in `~/.claude/settings.json` that run `claude_hook.py` on `UserPromptSubmit`, `Stop` and `Notification`. They pass on the chat's name, never your prompt or the answer. To turn it off, remove those hooks. If you move this folder, update the path in them.

## Reaching your PC anytime

On the PC, open **Settings > Devices > Reach my PC anytime**. Everything there is off until you switch it on.

- **Start with Windows:** Pawdeck is always running when you're signed in.
- **Wake from sleep:** checks whether your network card can be woken and gives you what a Wake on LAN app on your iPhone needs. This works on your own Wi-Fi.
- **Away from home:** uses [Tailscale](https://tailscale.com), a separate private network, so nothing is opened to the internet. Pawdeck only answers there while this is on.

## Updates

The panel asks GitHub once a day whether there's a new version, and shows it in **Settings** on the PC. Press **Update now** and it installs it, restarts and reconnects your devices. If the new version doesn't start, the old one comes back. You can also let it update by itself while nobody uses the PC, or switch the daily check off, both under **Settings > Devices > Version**.

## Trackpad

| On the screen | On the PC |
|---|---|
| Slide one finger | Move the cursor |
| Tap | Left click |
| Two-finger tap | Right click |
| Slide two fingers | Scroll |
| Hold still until it turns orange, then slide | Drag |

## How it works

- `server.py` serves the page, checks the PIN, measures the PC every second with `psutil`, and calls the Windows `SendInput` function to move the mouse and press keys.
- `live.py` reads music, volumes, the graphics card and busy apps.
- `finished.py` spots finished files: they stop changing and the app that made them lets go of them.
- `textbox.py` finds the text box under the cursor with UI Automation, the Windows feature screen readers use. It never reads what is already typed there.
- `shared.py` keeps the alarms, timer and note in `shared.json`, and `ring.py` is the alarm window on the PC.
- `pets.js` draws the pets and holds their brains, `look.js` has the themes and the Settings window, and `widgets.css` and `widgets.js` give app widgets their colors and buttons their icons.
- `home.py` speaks Apple's HomeKit protocol through HAP-python, `wrist.py` sends alerts to ntfy, and `screen.py` takes the snapshots.
- `discord.py` picks out the Discord notifications you asked for.
- `reach.py` checks whether the PC can be woken and whether Tailscale is connected.
- `apps.py` finds open apps, `paths.py` keeps your files apart from the program, and `updates.py` with `update_helper.py` installs new versions.
- `shelf.py` sends and receives shared files, and `desktop.py` handles the icon and starting up.
- `index.html` is the rest of the panel. It talks to the server over a WebSocket.
- Screens report touches about 60 times a second, so the server splits each movement into smaller steps to keep the cursor smooth.

## Security

- A new PIN is made on every start. A device that knew it gets its own long secret so it can come back. Delete `paired.json` in the settings folder and restart to make every device use the PIN again. Five wrong tries lock logins for a minute.
- Connections from other websites are refused.
- Only devices that have logged in can send files, and links to files are secret and stop working 10 minutes after they were last used. Removed files go to the Recycle Bin.
- Anyone with the PIN has full mouse and keyboard control of the PC.
- Song titles, app names, text box labels and finished file names are sent to the panel.
- A logged-in device can see the PC's screen when it asks for a snapshot.
- `connections.json` and `home.state` hold the Apple Home keys and your private alert topic. Don't share them.
- Traffic between the panel and your devices is **not encrypted**. Use it on a network you trust, and don't type passwords with it.

## Working on it

- `python tests/run.py` runs the tests. Add `--hardware` on a PC with sound and an NVIDIA card.
- `python tools/benchmark.py` measures speed. On a desktop PC: under 1% CPU and about 130 MB of memory with a device connected, a 48 KB page, and taps answered in a few milliseconds.
- To release: change `version.py`, write it down in `CHANGELOG.md`, commit, and push a tag like `v1.2.0`. GitHub then tests, signs and publishes it. If you make your own version of Pawdeck, set `REPO` in `updates.py` and run `python tools/make_key.py` first.

Pawdeck uses the [MIT license](LICENSE).

App names and logos belong to their owners. This project isn't connected to Apple, Discord, Spotify, Google, Microsoft, Adobe or Anthropic.

## Known limits

- iPhones and iPads only ring and light up while the panel is open on screen. The PC always rings while the server is running.
- The PC side is Windows only.
- Windows ignores simulated input while an app running as administrator is in front.
