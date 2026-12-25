// The look of app widgets, and the small icons on buttons.

const ICON = {
  mic: "M9 5a3 3 0 0 1 6 0v6a3 3 0 0 1-6 0zM5 11a7 7 0 0 0 14 0M12 18v3", ears: "M4 15v-3a8 8 0 0 1 16 0v3M4 14h3v6H5a1 1 0 0 1-1-1zM20 14h-3v6h2a1 1 0 0 0 1-1z",
  search: "M11 4a7 7 0 1 0 0 14 7 7 0 0 0 0-14zM16 16l5 5", bell: "M6 17V11a6 6 0 0 1 12 0v6l2 1H4zM10 21h4", plus: "M12 5v14M5 12h14", x: "M6 6l12 12M18 6 6 18",
  undo: "M9 14 4 9l5-5M4 9h10a6 6 0 0 1 0 12h-3", right: "M5 12h14M13 6l6 6-6 6", left: "M19 12H5M11 6l-6 6 6 6", reload: "M20 11a8 8 0 1 0-1 5M20 4v7h-7",
  play: "M7 4l13 8-13 8z", pause: "M8 5v14M16 5v14", next: "M5 5l10 7-10 7zM19 5v14", previous: "M19 5 9 12l10 7zM5 5v14",
  cut: "M6 4a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM6 15a2.5 2.5 0 1 0 0 5 2.5 2.5 0 0 0 0-5zM8 8l12 10M8 16 20 6", pointer: "M5 3l14 8-6 2-3 6z",
  trash: "M4 7h16M9 7V4h6v3M6 7l1 14h10l1-14", save: "M5 3h11l4 4v14H5zM8 3v5h7M8 21v-7h8v7", up: "M12 16V4M7 9l5-5 5 5M4 20h16", open: "M14 4h6v6M20 4l-9 9M18 14v6H4V6h6",
  prompt: "M4 6l6 6-6 6M13 18h7", globe: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM3 12h18M12 3c5 5 5 13 0 18-5-5-5-13 0-18", folder: "M3 6h6l2 3h10v11H3z",
  file: "M6 3h8l4 4v14H6zM9 12h6M9 16h6", camera: "M4 8h3l2-3h6l2 3h3v12H4zM12 10a4 4 0 1 0 0 8 4 4 0 0 0 0-8z", screen: "M3 4h18v12H3zM8 20h8M12 16v4",
  film: "M4 4h16v16H4zM8 4v16M16 4v16M4 9h4M4 15h4M16 9h4M16 15h4", down: "M12 4v12M7 11l5 5 5-5M4 20h16", clock: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM12 7v5l4 2",
  chevron: "M9 5l7 7-7 7", back: "M15 5l-7 7 7 7", drop: "M12 3c5 6 7 9 7 12a7 7 0 0 1-14 0c0-3 2-6 7-12z", leaf: "M5 19c0-9 5-14 15-14 0 10-5 15-12 13M5 19c3-5 6-7 10-9",
  paw: "M12 12c-3 0-6 3-6 6 0 3 3 2 6 2s6 1 6-2c0-3-3-6-6-6zM5 9v2M9.500 5v3M14.500 5v3M19 9v2", palette: "M12 3a9 9 0 1 0 0 18c2 0 2-1.500 1.500-3s.5-3 2.500-3h2a3 3 0 0 0 3-3c0-5-4-9-9-9zM8 9v.5M12 7v.5M16 9v.5",
  watch: "M7 7h10v10H7zM9 7l.5-4h5l.5 4M9 17l.5 4h5l.5-4",
  power: "M12 3v9M6.5 6.5a8 8 0 1 0 11 0",
  moon: "M20 14.5A8.5 8.5 0 1 1 9.5 4a7 7 0 0 0 10.500 10.500z",
  shield: "M12 3l8 3v6c0 5-3.500 8-8 9-4.500-1-8-4-8-9V6zM9 12l2.200 2.200L15.500 10",
  done: "M12 3a9 9 0 1 0 0 18 9 9 0 0 0 0-18zM8 12l3 3 5-6",
  phone: "M8 2h8a2 2 0 0 1 2 2v16a2 2 0 0 1-2 2H8a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2zM11 18.5h2",
  warning: "M12 3L22 20H2zM12 10v4.5M12 17.2v.1",
  gear: "M10.4 5.1L10.5 2.3L13.5 2.3L13.6 5.1L15.8 6.0L17.8 4.1L19.9 6.2L18.0 8.2L18.9 10.4L21.7 10.5L21.7 13.5L18.9 13.6L18.0 15.8L19.9 17.8L17.8 19.9L15.8 18.0L13.6 18.9L13.5 21.7L10.5 21.7L10.4 18.9L8.2 18.0L6.2 19.9L4.1 17.8L6.0 15.8L5.1 13.6L2.3 13.5L2.3 10.5L5.1 10.4L6.0 8.2L4.1 6.2L6.2 4.1L8.2 6.0zM12 9a3 3 0 1 0 0 6 3 3 0 0 0 0-6z",
  house: "M3 11l9-8 9 8M6 9v11h12V9", apps: "M4 4h7v7H4zM13 4h7v7h-7zM4 13h7v7H4zM13 13h7v7h-7z", check: "M5 13l5 5L20 7",
  sliders: "M4 7h9M17 7h3M15 5v4M4 17h3M11 17h9M9 15v4",
  lock: "M6 11h12v10H6zM8 11V8a4 4 0 0 1 8 0v3", pencil: "M4 20l1-5L16 4l4 4L9 19z", copy: "M8 8h12v13H8zM5 16H4V3h12v2", paste: "M6 5h12v16H6zM9 3h6v4H9z",
  quiet: "M4 9h4l5-5v16l-5-5H4zM17 9l5 6M22 9l-5 6", louder: "M4 9h4l5-5v16l-5-5H4zM17 9a4 4 0 0 1 0 6M20 6a8 8 0 0 1 0 12", softer: "M4 9h4l5-5v16l-5-5H4zM17 9a4 4 0 0 1 0 6",
};
const ICON_FOR = {
  Mute: "mic", Deafen: "ears", "Find chat": "search", Search: "search", "Find file": "search", "Next unread": "bell", "New chat": "plus", "New tab": "plus",
  "New folder": "folder", "Close tab": "x", "Reopen tab": "undo", Undo: "undo", "Next tab": "right", Back: "left", Reload: "reload", Play: "play", Pause: "pause",
  Run: "play", Next: "next", Previous: "previous", Prev: "previous", Cut: "cut", Razor: "cut", Select: "pointer", "Ripple delete": "trash", Save: "save", Export: "up",
  Open: "open", Commands: "prompt", Browser: "globe", Files: "folder", Notepad: "file", Screenshot: "camera", "Show desktop": "screen", "Lock PC": "lock",
  Rename: "pencil", Copy: "copy", Paste: "paste",
};
const drawIcon = (name) => `<svg class="icon" viewBox="0 0 24 24" aria-hidden="true"><path d="${ICON[name]}"/></svg>`;
function addIcon(button, label = button.textContent) {
  button.dataset.label = label;
  if (!ICON_FOR[label]) return button;
  button.classList.add("with-icon");
  button.innerHTML = drawIcon(ICON_FOR[label]);
  button.append(label);
  return button;
}

const BRANDS = {
  "discord.exe": ["discord", '<path d="M14 24q0-10 10-10h16q10 0 10 10v12q0 10-10 10H31l-9 8v-8q-8 0-8-10z" fill="#fff"/><circle cx="26" cy="30" r="4" fill="#5865f2"/><circle cx="38" cy="30" r="4" fill="#5865f2"/>'],
  "claude.exe": ["claude", `<g stroke="#d97757" stroke-width="6" stroke-linecap="round">${[...Array(10)].map((_, i) => `<path d="M32 ${i % 2 ? 25 : 23}V${i % 2 ? 9 : 5}" transform="rotate(${i * 36} 32 32)"/>`).join("")}</g>`],
  "spotify.exe": ["spotify", '<circle cx="32" cy="32" r="27" fill="#1ed760"/><path d="M22 40V28M29 44V20M36 41V25M43 37v-8" stroke="#06240f" stroke-width="4.5" stroke-linecap="round"/>'],
  "chrome.exe": ["chrome", '<circle cx="32" cy="32" r="22" fill="none" stroke="#e8453c" stroke-width="11" stroke-dasharray="46 138.2"/><circle cx="32" cy="32" r="22" fill="none" stroke="#f9bb2d" stroke-width="11" stroke-dasharray="46 138.2" stroke-dashoffset="-46"/><circle cx="32" cy="32" r="22" fill="none" stroke="#34a853" stroke-width="11" stroke-dasharray="46.2 138" stroke-dashoffset="-92"/><circle cx="32" cy="32" r="11" fill="#4285f4"/>'],
  "code.exe": ["code", '<path d="M23 18 9 32l14 14M41 18l14 14-14 14M36 12 28 52" fill="none" stroke="#3794ff" stroke-width="6" stroke-linecap="round" stroke-linejoin="round"/>'],
  "adobe premiere pro.exe": ["premiere", '<rect x="6" y="14" width="34" height="13" rx="3" fill="#e3a0ff"/><rect x="24" y="31" width="34" height="13" rx="3" fill="#9d5fd6"/><path d="M31 6v52" stroke="#ff7ac2" stroke-width="3"/><path d="M26 5h10l-5 7z" fill="#ff7ac2"/>'],
  "explorer.exe": ["windows", '<path d="M6 16h20l6 7h26v31H6z" fill="#f2b632"/><path d="M6 28h52v26H6z" fill="#ffd566"/>'],
};
const markOf = (app) => BRANDS[app] ? `<svg class="decor mark" viewBox="0 0 64 64" aria-hidden="true">${BRANDS[app][1]}</svg>` : "";

// Called once for every widget, right after it's made.
function dress(id, tile) {
  const app = id.startsWith("app:") ? id.slice(4) : "";
  if (BRANDS[app]) {
    tile.dataset.brand = BRANDS[app][0];
    tile.insertAdjacentHTML("afterbegin", markOf(app));
  }
  for (const button of tile.querySelectorAll(".buttons [data-key]")) {
    const [icon, label] = { volume_down: ["softer", "Volume down"], mute: ["quiet", "Mute"], volume_up: ["louder", "Volume up"],
      previous: ["previous", "Previous"], play: ["play", "Play or pause"], next: ["next", "Next"] }[button.dataset.key];
    button.setAttribute("aria-label", label);
    button.classList.add("with-icon");
    button.innerHTML = drawIcon(icon);
  }
}
