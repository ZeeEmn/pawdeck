// How the panel looks: themes and everything in the Customize window.
// Each device remembers its own look, and can send it to the others.

// name: [background, widget, button, text, quiet text, accent, glow ("" follows the time of day)]
const THEMES = {
  Cozy: ["#1b1512", "#2a211c", "#43362d", "#fbf1e4", "#c9b8a6", "#ff9147", ""],
  Coffee: ["#1c1310", "#2e211b", "#4a372d", "#f7eadf", "#cdb5a4", "#dda66c", "#553725"],
  Midnight: ["#0d1120", "#171d33", "#2a3356", "#eef1ff", "#aab4d8", "#8fa8ff", "#25306b"],
  Forest: ["#0f1a14", "#1a2a20", "#2d4636", "#eef7ef", "#a9c4b0", "#7fd08f", "#2a5238"],
  Ocean: ["#08191f", "#11292f", "#20444d", "#e8f8fa", "#9dc2c9", "#4fd1d9", "#12505c"],
  Sunset: ["#231020", "#36192f", "#57304c", "#ffeef5", "#dcb0c8", "#ff8a7a", "#7a2b4b"],
  Lavender: ["#191525", "#272138", "#40375c", "#f3effd", "#bdb3d8", "#c3a6ff", "#4a3b78"],
  Neon: ["#0e0718", "#1b0f2e", "#362253", "#f6eaff", "#bda4dd", "#ff5fd2", "#3b1470"],
  Terminal: ["#06120a", "#0b1d11", "#173a22", "#c9ffd6", "#84cb9a", "#4dff88", "#0d3a1d"],
  Black: ["#000000", "#121212", "#2a2a2a", "#f5f5f5", "#ababab", "#ffffff", "#000000"],
  Cream: ["#f7efe2", "#fffaf1", "#ecdfc9", "#35281b", "#6f5d49", "#a94a20", "#f2d9b4"],
  Cherry: ["#fdeef0", "#ffffff", "#f9dbe1", "#3d1a24", "#734c59", "#c0335a", "#f8cdd6"],
  Mint: ["#eaf6ef", "#ffffff", "#d3ebdd", "#173328", "#426054", "#1a704c", "#bfe6d0"],
  Paper: ["#f2f2ef", "#ffffff", "#e2e2dd", "#1c1c1a", "#5c5c57", "#1c1c1a", "#dcdcd6"],
};
const FONTS = {
  Rounded: 'ui-rounded, "Nunito", "Segoe UI Variable", system-ui, sans-serif',
  Plain: "system-ui, sans-serif",
  Serif: 'ui-serif, "New York", Georgia, serif',
  Typewriter: 'ui-monospace, "SF Mono", Consolas, monospace',
  Handwritten: '"Bradley Hand", "Segoe Print", "Comic Sans MS", cursive',
};
const TINTS = ["", "#e5484d", "#f2a33a", "#3fa66b", "#3b82d6", "#8b5fd6", "#d6539b"];  // colours for single widgets
const FIRST_LOOK = { theme: "Cozy", accent: "", font: "Rounded", corners: 22, space: 10, size: 100, solid: 100,
  background: "glow", artTint: true, titles: true, clock24: false, seconds: false, greeting: "", petSize: 100, pets: "explore", saver: false, designs: true, glass: true,
  popSmall: false, popClaude: true, popDiscord: true, popRender: true, popDownload: true, popOther: true };
const STAYS_HERE = ["pets", "saver", "size", "popSmall", "popClaude", "popDiscord", "popRender", "popDownload", "popOther"];  // how much this device should do and fit, so never shared

let look = { ...FIRST_LOOK };
try { look = { ...FIRST_LOOK, ...JSON.parse(localStorage.getItem("look")) }; } catch { /* first visit */ }
let photo = "";
try { photo = localStorage.getItem("photo") || ""; } catch { /* private mode */ }
let whenLookChanges = () => {};  // set by the page

function brightness(colour) {  // how bright a colour looks, from 0 to 1, as used for contrast
  const [r, g, b] = [1, 3, 5].map((i) => parseInt(colour.slice(i, i + 2), 16) / 255)
    .map((v) => v <= .04045 ? v / 12.92 : ((v + .055) / 1.055) ** 2.4);
  return .2126 * r + .7152 * g + .0722 * b;
}
const readableOn = (colour) => brightness(colour) > .179 ? "#17110d" : "#ffffff";

// --- Liquid glass ---
const parts = (colour) => [1, 3, 5].map((i) => parseInt(colour.slice(i, i + 2), 16));
const joined = (rgb) => `#${rgb.map((v) => Math.round(Math.min(255, Math.max(0, v))).toString(16).padStart(2, "0")).join("")}`;
const mix = (from, to, amount) => joined(parts(from).map((v, i) => v + (parts(to)[i] - v) * amount));
const contrast = (a, b) => { const [x, y] = [brightness(a), brightness(b)].sort((p, q) => q - p); return (x + .05) / (y + .05); };
function turnHue(colour, degrees) {  // a colour from elsewhere on the colour wheel, equally strong
  const [r, g, b] = parts(colour), a = degrees * Math.PI / 180, c = Math.cos(a), s = Math.sin(a);
  return joined([
    r * (.213 + c * .787 - s * .213) + g * (.715 - c * .715 - s * .715) + b * (.072 - c * .072 + s * .928),
    r * (.213 - c * .213 + s * .143) + g * (.715 + c * .285 + s * .14) + b * (.072 - c * .072 - s * .283),
    r * (.213 - c * .213 - s * .787) + g * (.715 - c * .715 + s * .715) + b * (.072 + c * .928 + s * .072)]);
}
let readableBlob = (colour) => colour;  // set for the current theme by makeGlass
function makeGlass([bg, , , text, themeSoft], accent, glow, light) {
  const sheet = "#ffffff", tile = light ? .58 : .09, button = light ? .10 : .13;
  const under = light ? "#000000" : "#ffffff";  // buttons are a little darker on light glass, lighter on dark
  const soft = mix(themeSoft, text, light ? .3 : .55);  // quiet text needs a bit more strength on colour
  readableBlob = (wish) => {
    for (let strength = light ? .55 : .66; strength > 0; strength -= .02) {  // as colourful as the text allows
      const blob = mix(bg, wish, strength), pane = mix(blob, sheet, tile);
      if (contrast(soft, pane) >= 4.6 && contrast(text, mix(pane, under, button)) >= 4.6 && contrast(soft, blob) >= 4.6) return blob;
    }
    return bg;
  };
  const blobs = [accent, turnHue(accent, 150), glow || turnHue(accent, 220)].map(readableBlob);
  const clear = (colour, amount) => `rgb(${parts(colour).join(" ")} / ${amount})`;
  return { blobs, soft, tile: clear(sheet, tile), raised: clear(under, button), edge: clear("#ffffff", light ? .75 : .2), shine: clear("#ffffff", light ? .95 : .38) };
}

function applyLook() {
  const [bg, tile, raised, text, soft, themeAccent, glow] = THEMES[look.theme] || THEMES.Cozy;
  const accent = /^#[0-9a-f]{6}$/i.test(look.accent) ? look.accent : themeAccent;
  const light = brightness(bg) > .4;
  const root = document.documentElement;
  const hourly = { morning: "#c98a5a", day: "#6d8f9c", evening: "#b0523a", night: "#4f4890" }[root.dataset.time];
  const glass = makeGlass(THEMES[look.theme] || THEMES.Cozy, accent, glow ? turnHue(accent, 220) : hourly, light);
  const set = (name, value) => value === "" ? root.style.removeProperty(name) : root.style.setProperty(name, value);
  for (const [name, value] of Object.entries({
    "--bg": bg, "--raised": raised, "--text": text, "--soft": soft, "--accent": accent, "--on-accent": readableOn(accent),
    "--solid": tile, "--tile": look.solid >= 100 ? tile : `color-mix(in srgb, ${tile} ${look.solid}%, transparent)`,
    "--theme-glow": look.background === "plain" ? bg : glow, "--corners": `${look.corners}px`, "--space": `${look.space}px`,
    "--size": look.size / 100, "--font": FONTS[look.font] || FONTS.Rounded, "--pet-size": look.petSize / 100,
    ...(look.glass ? { "--soft": glass.soft, "--tile": look.background === "photo" ? `color-mix(in srgb, ${tile} 72%, transparent)` : glass.tile, "--raised": glass.raised,
      "--field": `color-mix(in srgb, ${bg} ${light ? 40 : 55}%, transparent)` } : { "--field": "" }),
    "--blob-a": look.background === "plain" ? bg : glass.blobs[0], "--blob-a-plain": glass.blobs[0], "--blob-b": look.background === "plain" ? bg : glass.blobs[1], "--blob-c": look.background === "plain" ? bg : glass.blobs[2],
    "--glass-edge": glass.edge, "--glass-shine": glass.shine,
    "--photo": look.background === "photo" && photo ? `url(${photo})` : "",
  })) set(name, value);
  root.style.colorScheme = light ? "light" : "dark";
  root.classList.toggle("light", light);
  root.classList.toggle("no-titles", !look.titles);
  root.classList.toggle("saver", look.saver);
  root.classList.toggle("designs", look.designs);
  root.classList.toggle("glass", look.glass);
  setting("lookSolid").disabled = look.glass;
  root.classList.toggle("photo", look.background === "photo" && Boolean(photo));
  root.classList.toggle("art-tint", look.artTint && !light && look.background === "glow");
  document.querySelector("meta[name=theme-color]").content = bg;
  whenLookChanges();
  return { accentColor: accent.toLowerCase(), accentInk: readableOn(accent) };
}
function changeLook(changes) {
  Object.assign(look, changes);
  try { localStorage.setItem("look", JSON.stringify(look)); } catch { /* private mode */ }
  applyLook();
}

// --- The Customize window ---
const customize = document.createElement("dialog");
customize.id = "customize";
// Rows are switches, choices, or doors to another page. PC-only rows show on the PC's own dashboard.
const switchRow = (id, label, note = "", attribute = `data-look="${id.startsWith("look") ? id[4].toLowerCase() + id.slice(5) : id}"`) =>
  `<label class="line" for="${id}"><span>${label}${note && `<small>${note}</small>`}</span><input type="checkbox" role="switch" id="${id}" ${attribute}></label>`;
const door = (page, icon, note = "", id = "") =>
  `<button type="button" class="line" data-go="${page}">${icon && drawIcon(icon)}<span>${page}<small${id && ` id="${id}"`}>${note}</small></span>${drawIcon("chevron")}</button>`;
const sliderRow = (id, key, label, low, high, step) =>
  `<label class="line" for="${id}"><span>${label}</span><input type="range" id="${id}" data-look="${key}" min="${low}" max="${high}" step="${step}"></label>`;
const group = (...rows) => `<div class="group">${rows.join("")}</div>`;
const pcGroup = (...rows) => `<div class="group pc-only">${rows.join("")}</div>`;
const settingsPage = (name, parent, ...content) => `<section data-name="${name}" data-parent="${parent}" hidden>${content.join("")}</section>`;

customize.innerHTML = `
  <div class="top"><button type="button" id="settingsBack" aria-label="Back" hidden>${drawIcon("back")}</button><h2 id="settingsTitle">Settings</h2><button type="button" data-close>Done</button></div>
  <section data-name="Settings">
    <div class="quick">
      <button type="button" data-quick="glass">${drawIcon("drop")}Glass</button>
      <button type="button" data-quick="pets">${drawIcon("paw")}Pets out</button>
      <button type="button" data-quick="saver">${drawIcon("leaf")}Save power</button>
    </div>
    <div class="pc-only" id="updateReady" hidden>${group(door("Updates", "down", "", "updateNote"))}</div>
    ${group(door("Appearance", "palette", "Themes, colors, background"), door("Notifications", "bell", "Claude, Discord, renders"), door("Pets", "paw", "Add, name, say bye"))}
    ${pcGroup(door("Devices", "screen", "Add an iPhone or iPad"), door("Watch and Siri", "watch", "Apple Home and shortcuts"))}
    ${group(door("Advanced", "sliders", "Sizes, clock, small details"))}
  </section>` +
  settingsPage("Appearance", "Settings", `<div class="themes" id="someThemes"></div>`,
    group(door("All themes", "", "14 to choose from"), door("Accent color", "", "", "accentNote"), door("Background", "", "", "backgroundNote"), door("Font", "", "", "fontNote")),
    `<button type="button" id="lookShare" class="wide-button">Use this look on all my devices</button>`) +
  settingsPage("All themes", "Appearance", `<div class="themes" id="allThemes"></div>`) +
  settingsPage("Accent color", "Appearance", group(`<label class="line" for="lookAccent"><span>Your own color</span><input type="color" id="lookAccent"></label>`),
    `<button type="button" id="accentReset" class="wide-button">Use the theme's color</button>`) +
  settingsPage("Background", "Appearance", `<div class="choices" data-choice="background"><button type="button" value="glow">Glow</button><button type="button" value="plain">Plain</button><button type="button" value="photo">Your photo</button></div>
    <input type="file" id="photoFile" accept="image/*" aria-label="Choose a photo" hidden>`, group(switchRow("lookArt", "Match album art while music plays", "", 'data-look="artTint"'))) +
  settingsPage("Font", "Appearance", `<div class="choices fonts" data-choice="font"></div>`) +
  settingsPage("Notifications", "Settings",
    `<p>What pops up on this device</p>`, group(switchRow("popClaude", "Claude", "Finishes or needs you"), switchRow("popDiscord", "Discord", "Set up on your PC", ), switchRow("popRender", "Renders"),
      switchRow("popDownload", "Downloads"), switchRow("popOther", "Everything else", "Like your own scripts")),
    group(switchRow("popSmall", "Small bar instead of a card")),
    pcGroup(door("Discord options", "", "", "discordNote"), door("Alerts on Apple Watch", "", "", "wristNote"))) +
  settingsPage("Discord options", "Notifications", group(switchRow("discordOn", "Pass on Discord from this PC", "To every device with the panel open", 'data-connect="discord"')),
    `<div id="discordSetup" hidden>`, group(`<label class="line" for="discordWho"><span>Which messages</span><select id="discordWho"><option value="mentions">Only mentions</option><option value="direct">Mentions and direct messages</option><option value="all">Everything</option></select></label>`,
      `<label class="line stacked" for="discordNames"><span>Your Discord names<small>With commas between, so it knows which mentions are yours</small></span><input type="text" id="discordNames" maxlength="200" placeholder="name, nickname" autocomplete="off"></label>`,
      switchRow("discordHide", "Hide who wrote and what they said", "", "")), `</div>`) +
  settingsPage("Alerts on Apple Watch", "Notifications", group(switchRow("wristOn", "Send alerts to my Watch", "Through ntfy.sh, a free service outside your network", 'data-connect="wrist"')),
    `<div id="wristSetup" hidden><ol><li>Get the free <b>ntfy</b> app on your iPhone and allow notifications.</li><li>Tap <b>+</b> there and subscribe to the topic below. Keep it private, because anyone who has it can read your alerts.</li></ol>
      <b id="wristTopic"></b><div class="choices"><button type="button" id="wristShare">Send topic to my iPhone</button><button type="button" id="wristTest">Send a test</button></div>`,
      group(switchRow("wristNames", "Include names", "Files, chats, alarms and Discord. Off, alerts only say what happened.", 'data-connect="names"')), `</div>`) +
  settingsPage("Pets", "Settings", `<div id="petList"></div>`, group(door("Add a pet", "plus", "Up to six")),
    `<p>On this device they</p><div class="choices" data-choice="pets"><button type="button" value="explore">Explore every tab</button><button type="button" value="home">Stay on their tab</button><button type="button" value="still">Sit still</button></div>`,
    group(sliderRow("lookPetSize", "petSize", "Size", 60, 180, 10))) +
  settingsPage("Add a pet", "Pets", `<div class="species"></div>`) +
  settingsPage("Devices", "Settings", group(door("Add an iPhone or iPad", "plus", "Shows the QR code"), door("Reach my PC anytime", "", "Start, wake and away from home"), door("Version", "", "", "versionNote")),
    `<button type="button" id="yourFiles" class="wide-button">Open the folder with my settings</button>`,
    `<button type="button" id="quitPanel" class="wide-button">Stop the panel</button>`) +
  settingsPage("Reach my PC anytime", "Devices", `<div class="reach" id="reachTiles" role="status"></div>`,
    group(switchRow("autostart", "Start with Windows", "Pawdeck is always running when you're signed in", "").replace("<span>", drawIcon("power") + "<span>"),
      switchRow("wakeOn", "Wake from sleep", "A signal over your network wakes this PC", 'data-connect="wake"').replace("<span>", drawIcon("moon") + "<span>"),
      switchRow("awayOn", "Away from home", "A private, encrypted network through Tailscale", 'data-connect="away"').replace("<span>", drawIcon("shield") + "<span>")),
    `<div id="leaveCard" hidden><h3 id="leaveTitle"></h3><ul id="leaveList"></ul></div>`,
    `<div id="wakeSetup" hidden><h3>Wake from sleep</h3><p id="wakeState"></p><div id="wakeSteps"><ol><li>On your iPhone, get a free <b>Wake on LAN</b> app from the App Store.</li>
      <li>Add this PC to it:<br>MAC address <b id="wakeMac"></b><br>Broadcast address <b id="wakeCast"></b><br>Port <b>9</b></li><li>When your PC sleeps, wake it there first, then open Pawdeck.</li></ol>
      <button type="button" id="wakeShare" class="wide-button">Send these to my iPhone</button><p>This works on your own Wi-Fi. From somewhere else, it also needs a device at home that's always on.</p></div></div>
    <div id="awaySetup" hidden><h3>Away from home</h3><p id="awayState"></p><div id="awayGet"><ol><li>Install Tailscale on this PC and sign in. It's free for personal use.</li><li>Install it on your iPhone and sign in with the same account.</li><li>Come back here for a new QR code.</li></ol>
      <button type="button" id="awayOpen" class="wide-button">Open Tailscale's website</button></div>
      <div id="awayReady" hidden><div class="invite"><img id="awayCode" alt="QR code that opens Pawdeck through Tailscale"><div>With Tailscale on, scan this with your iPhone.<br><br>Or open <b id="awayAddress"></b> and enter <b id="awayPin"></b></div></div>
      <p>Do this at home, and only once. Then tap Share, <b>Add to Home Screen</b>, open it from there and enter the PIN one more time. The login lasts longer there than in a Safari tab.</p></div>
      ${group(door("Backup password", "lock", "", "backupNote"))}</div>`) +
  settingsPage("Backup password", "Reach my PC anytime", `<p>For when you're out and Pawdeck asks for a PIN you can't see. It only works through Tailscale.</p>`,
    group(`<label class="line stacked" for="backupNew"><span>New password<small>At least 10 characters. Keep a copy in your password manager.</small></span><input type="password" id="backupNew" maxlength="200" autocomplete="new-password"></label>`),
    `<p id="backupSaid" role="status"></p><button type="button" id="backupSave" class="wide-button">Save</button><button type="button" id="backupRemove" class="wide-button" hidden>Remove the backup password</button>`) +
  settingsPage("Add an iPhone or iPad", "Devices", `<div class="invite"><img id="inviteCode" alt="QR code that opens the panel"><div>Scan this with its camera, on the same Wi-Fi.<br><br>Or open <b id="inviteAddress"></b> and enter <b id="invitePin"></b></div></div>`) +
  settingsPage("Updates", "Settings", `<p id="updateState">You have the newest version</p><div id="updateNotes"></div><button type="button" id="updateNow" class="wide-button" hidden>Update now</button>`) +
  settingsPage("Version", "Devices", `<p id="updateWhy"></p><div id="updateSetup">`, group(switchRow("updateLook", "Look for updates once a day", "Asks GitHub for the newest version", 'data-connect="update_look"'),
      switchRow("updateAuto", "Install them by themselves", "While nobody is using the PC", 'data-connect="update_auto"')), `<button type="button" id="updateCheck" class="wide-button">Check now</button></div>`) +
  settingsPage("Watch and Siri", "Settings", group(door("Apple Home", "", "", "homeNote"), door("Watch shortcuts", "", "", "watchNote"))) +
  settingsPage("Apple Home", "Watch and Siri", group(switchRow("homeOn", "Control this PC from Apple Home", "Watch, iPhone, iPad and Siri", 'data-connect="home"')),
    `<div id="homeSetup" hidden><div class="invite"><img id="homePicture" alt="Apple Home setup code"><div>In the <b>Home</b> app, tap <b>+</b>, then <b>Add Accessory</b>, and scan this.<br><br>Or tap <b>More options</b> and enter <b id="homeCode"></b></div></div>
      <p>Apple says it isn't certified, which is normal for something you made. Tap <b>Add Anyway</b>.</p></div><p id="homePaired" hidden>Connected. Try "Hey Siri, turn on Lock PC".</p>`) +
  settingsPage("Watch shortcuts", "Watch and Siri", group(switchRow("watchOn", "Let Apple's Shortcuts app talk to this PC", "", 'data-connect="watch"')),
    `<div id="watchSetup" hidden><p>Start here, then copy the links from the Share tab on your iPhone. Keep them private, because they control this PC.</p>
      <button type="button" id="watchShare" class="wide-button">Send the 3 links to my iPhone</button>
      <h3>My PC: a menu on your wrist</h3>
      <ol><li>In Shortcuts, tap + and name it "My PC".</li><li>Add <b>Get Contents of URL</b> and paste the link ending in <b>menu</b>.</li><li>Add <b>Choose from List</b>.</li>
      <li>Add <b>Get Contents of URL</b> again and paste the link ending in <b>run</b>. Open its options: Method <b>POST</b>, Request Body <b>JSON</b>, then add a Text field called <b>choice</b> and set it to <b>Chosen Item</b>.</li><li>Add <b>Show Result</b>.</li></ol>
      <h3>Tell my PC: speak, and it lands in Share</h3>
      <ol><li>Make another one called "Tell my PC" and add <b>Dictate Text</b>.</li><li>Add <b>Get Contents of URL</b> with the link ending in <b>tell</b>: Method <b>POST</b>, Request Body <b>JSON</b>, a Text field called <b>text</b> set to <b>Dictated Text</b>.</li><li>Add <b>Show Result</b>.</li></ol>
      <p>For each one, tap its name, then Details, and turn on <b>Show on Apple Watch</b>. Try it on the iPhone first.</p>
      <button type="button" id="watchNew" class="wide-button">Make new links</button></div>`) +
  settingsPage("Advanced", "Settings", `<p>Widgets</p>`, group(sliderRow("lookSize", "size", "Size", 80, 150, 5), sliderRow("lookCorners", "corners", "Round corners", 0, 40, 2), sliderRow("lookSpace", "space", "Space between", 2, 28, 2),
      sliderRow("lookSolid", "solid", "Solid, without glass", 40, 100, 5), switchRow("lookTitles", "Show titles"), switchRow("lookDesigns", "App colors")),
    `<p>Clock</p>`, group(`<label class="line" for="lookGreeting"><span>Your name in the greeting</span><input type="text" id="lookGreeting" maxlength="30" placeholder="Name" autocomplete="off"></label>`,
      switchRow("look24", "24-hour clock", "", 'data-look="clock24"'), switchRow("lookSeconds", "Show seconds")),
    `<p>Alarm banner on the PC</p><div class="choices" id="bannerSide"><button type="button" value="top">From the top</button><button type="button" value="right">From the right</button></div>
    <button type="button" id="lookReset" class="wide-button">Reset how everything looks</button>`);

// Moving between the pages
function openSettingsPage(name) {
  for (const section of customize.querySelectorAll("section")) {
    section.hidden = section.dataset.name !== name;
    if (!section.hidden) customize.dataset.parent = section.dataset.parent || "";
  }
  customize.querySelector("#settingsTitle").textContent = name;
  customize.querySelector("#settingsBack").hidden = !customize.dataset.parent;
  customize.scrollTop = 0;
}
document.body.append(customize);
const setting = (id) => customize.querySelector(`#${id}`);

function themeButton(name) {
  const [bg, tile, , text, , accent] = THEMES[name];
  const button = document.createElement("button");
  button.type = "button";
  button.value = name;
  button.style.cssText = `background:${bg};color:${text}`;
  button.innerHTML = `<i style="background:${tile}"><i style="background:${accent}"></i></i>${name}`;
  button.addEventListener("click", () => { changeLook({ theme: name, accent: "" }); showChoices(); });
  return button;
}
setting("allThemes").append(...Object.keys(THEMES).map(themeButton));
for (const name in FONTS) {
  const button = document.createElement("button");
  button.type = "button";
  button.value = button.textContent = name;
  button.style.fontFamily = FONTS[name];
  customize.querySelector(".fonts").append(button);
}
const QUICK = {  // the big buttons: whether each is on, and what a tap changes
  glass: [() => look.glass, () => ({ glass: !look.glass })],
  pets: [() => look.pets === "explore" && !look.saver, () => (look.pets === "explore" && !look.saver ? { pets: "home" } : { pets: "explore", saver: false })],
  saver: [() => look.saver, () => ({ saver: !look.saver })],
};
function showChoices() {
  // The page shows the theme in use plus a few others, and the rest are one tap away.
  const few = [...new Set([look.theme, "Cozy", "Midnight", "Forest", "Lavender", "Cream", "Cherry"])].slice(0, 6);
  setting("someThemes").replaceChildren(...few.map(themeButton));
  for (const button of customize.querySelectorAll("[data-quick]")) button.setAttribute("aria-pressed", QUICK[button.dataset.quick][0]());
  setting("accentNote").textContent = look.accent ? "Your own" : "From the theme";
  setting("backgroundNote").textContent = { glow: "Glow", plain: "Plain", photo: "Your photo" }[look.background];
  setting("fontNote").textContent = look.font;
  for (const button of customize.querySelectorAll(".themes button")) button.setAttribute("aria-pressed", button.value === look.theme);
  for (const group of customize.querySelectorAll("[data-choice]")) {
    for (const button of group.children) button.setAttribute("aria-pressed", button.value === look[group.dataset.choice]);
  }
  for (const input of customize.querySelectorAll("[data-look]")) {
    if (input.type === "checkbox") input.checked = look[input.dataset.look];
    else input.value = look[input.dataset.look];
  }
  setting("lookAccent").value = applyLook().accentColor;
  setting("lookGreeting").value = look.greeting;
}
customize.addEventListener("input", ({ target }) => {
  const name = target.dataset.look;
  if (name) changeLook({ [name]: target.type === "checkbox" ? target.checked : Number(target.value) });
  if (target.id === "lookAccent") changeLook({ accent: target.value });
  if (target.id === "lookGreeting") changeLook({ greeting: target.value.trim() });
});
customize.addEventListener("click", ({ target }) => {
  const choice = target.closest("[data-choice]")?.dataset.choice;
  if (choice && target.value) {
    if (target.value === "photo") setting("photoFile").click();
    if (target.value !== "photo" || photo) changeLook({ [choice]: target.value });
    showChoices();
  }
  const page = target.closest("[data-go]")?.dataset.go, quick = target.closest("[data-quick]")?.dataset.quick;
  if (page) openSettingsPage(page);
  if (quick) { changeLook(QUICK[quick][1]()); showChoices(); }
  if (target.closest("#settingsBack")) openSettingsPage(customize.dataset.parent);
  if (target === customize || "close" in target.dataset) customize.close();  // a click outside lands on the dialog itself
});
setting("accentReset").addEventListener("click", () => { changeLook({ accent: "" }); showChoices(); });
setting("lookReset").addEventListener("click", () => { changeLook({ ...FIRST_LOOK }); showChoices(); });
setting("photoFile").addEventListener("change", async ({ target }) => {
  try {
    const picture = await createImageBitmap(target.files[0]);
    const shrink = Math.min(1, 1600 / Math.max(picture.width, picture.height));  // small enough to remember
    const canvas = document.createElement("canvas");
    canvas.width = picture.width * shrink;
    canvas.height = picture.height * shrink;
    canvas.getContext("2d").drawImage(picture, 0, 0, canvas.width, canvas.height);
    photo = canvas.toDataURL("image/jpeg", .8);
    changeLook({ background: "photo", solid: Math.min(look.solid, 85) });
    localStorage.setItem("photo", photo);
  } catch { showNotice("That photo couldn't be used or saved. Try a smaller one."); }
  target.value = "";
  showChoices();
});
function openCustomize() {
  openSettingsPage("Settings");
  showChoices();
  customize.showModal();
}
