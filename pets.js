// The pets: how each one looks, and how they walk around.
// Everything is drawn in a 200 x 150 box, facing you.

const INK = "#2b1a12";
const SPECIES = {
  cat: {
    label: "Cat", sound: "Meow", main: "#ff9147", dark: "#d66a2c", light: "#ffe2c6",
    tail: '<path d="M138 132c30 4 42-16 32-34-5-9-15-5-12 3 5 13-6 19-20 15z" fill="#e67a35"/>',
    ears: '<path d="M62 50 58 14l28 18zM138 50l4-36-28 18z" fill="#ff9147"/><path d="m66 40-2-15 13 9zM134 40l2-15-13 9z" fill="#ffc6a1"/>',
    marks: '<path d="M97 27h6v15h-6zM85 29h5v11h-5zM110 29h5v11h-5z" fill="#d66a2c"/><ellipse cx="100" cy="78" rx="20" ry="13" fill="#ffe2c6"/><path d="M56 66l-17-4M56 73l-17 3M144 66l17-4M144 73l17 3" stroke="#ffe2c6" stroke-width="2" stroke-linecap="round"/>',
    nose: '<path d="M95 71h10l-5 6z" fill="#d96b6b"/>',
  },
  capybara: {
    label: "Capybara", sound: "Ok, relax", main: "#b07c4f", dark: "#8a5c37", light: "#c99a6d", eyes: [72, 128, 52, 5],
    body: '<rect x="42" y="78" width="116" height="66" rx="33" fill="#b07c4f"/><ellipse cx="100" cy="126" rx="34" ry="16" fill="#c99a6d"/>',
    head: '<rect x="56" y="26" width="88" height="76" rx="30" fill="#b07c4f"/>',
    ears: '<ellipse cx="66" cy="29" rx="10" ry="9" fill="#8a5c37"/><ellipse cx="134" cy="29" rx="10" ry="9" fill="#8a5c37"/>',
    marks: '<rect x="70" y="58" width="60" height="42" rx="19" fill="#8a5c37"/><circle cx="100" cy="15" r="13" fill="#ff9d2e"/><path d="M100 4q9-7 13 0-6 5-13 0z" fill="#5fa84a"/>',
    nose: '<ellipse cx="91" cy="70" rx="4" ry="3" fill="#2b1a12"/><ellipse cx="109" cy="70" rx="4" ry="3" fill="#2b1a12"/>', mouth: 84,
  },
  dog: {
    label: "Dog", sound: "Woof", main: "#e8b777", dark: "#a8713a", light: "#fff1dc",
    tail: '<path d="M140 120c22-2 30-20 24-36-3-8-13-4-12 3 2 12-4 20-16 22z" fill="#a8713a"/>',
    head: '<ellipse cx="100" cy="62" rx="43" ry="38" fill="#e8b777"/>',
    ears: '<path d="M64 34c-22-4-30 20-26 44 2 12 18 10 20-2zM136 34c22-4 30 20 26 44-2 12-18 10-20-2z" fill="#a8713a"/>',
    marks: '<ellipse cx="121" cy="56" rx="15" ry="17" fill="#c98f4f"/><ellipse cx="100" cy="80" rx="24" ry="17" fill="#fff1dc"/><path d="M95 88h10v7a5 5 0 0 1-10 0z" fill="#ec8a8a"/>',
    nose: '<ellipse cx="100" cy="71" rx="7" ry="5" fill="#2b1a12"/>',
  },
  bunny: {
    label: "Bunny", sound: "Sniff sniff", main: "#f4ece6", dark: "#dccfc6", light: "#ffffff",
    tail: '<circle cx="148" cy="122" r="12" fill="#ffffff"/>',
    ears: '<ellipse cx="80" cy="14" rx="12" ry="34" fill="#f4ece6" transform="rotate(-8 80 14)"/><ellipse cx="120" cy="14" rx="12" ry="34" fill="#f4ece6" transform="rotate(8 120 14)"/><ellipse cx="80" cy="16" rx="6" ry="24" fill="#f7b9c0" transform="rotate(-8 80 16)"/><ellipse cx="120" cy="16" rx="6" ry="24" fill="#f7b9c0" transform="rotate(8 120 16)"/>',
    marks: '<circle cx="68" cy="74" r="8" fill="#f9cdd2"/><circle cx="132" cy="74" r="8" fill="#f9cdd2"/>',
    nose: '<path d="M95 70h10l-5 6z" fill="#e58a97"/><path d="M96 83h8v6h-8z" fill="#ffffff" stroke="#dccfc6"/>',
  },
  frog: {
    label: "Frog", sound: "Ribbit", main: "#7cc15e", dark: "#549a3a", light: "#dff2c4", eyes: [74, 126, 32, 7], mouth: "wide",
    ears: '<circle cx="74" cy="33" r="19" fill="#7cc15e"/><circle cx="126" cy="33" r="19" fill="#7cc15e"/><g data-for="calm work music"><circle cx="74" cy="32" r="13" fill="#fff"/><circle cx="126" cy="32" r="13" fill="#fff"/></g>',
    head: '<ellipse cx="100" cy="66" rx="50" ry="32" fill="#7cc15e"/>',
    marks: '<circle cx="64" cy="72" r="7" fill="#f2a5a0"/><circle cx="136" cy="72" r="7" fill="#f2a5a0"/>',
    nose: '<circle cx="95" cy="62" r="1.8" fill="#2b1a12"/><circle cx="105" cy="62" r="1.8" fill="#2b1a12"/>',
  },
  penguin: {
    label: "Penguin", sound: "Honk", main: "#46506e", dark: "#343c55", light: "#ffffff", feet: "#f5a33c",
    tail: '<path d="M54 98c-18 8-24 26-18 34 8 0 18-8 24-18zM146 98c18 8 24 26 18 34-8 0-18-8-24-18z" fill="#343c55"/>',
    body: '<ellipse cx="100" cy="106" rx="47" ry="39" fill="#46506e"/><ellipse cx="100" cy="114" rx="33" ry="31" fill="#fff"/>',
    marks: '<path d="M100 46c-8-14-38-8-36 16 1 18 18 30 36 30s35-12 36-30c2-24-28-30-36-16z" fill="#fff"/><circle cx="72" cy="74" r="6" fill="#f9cdd2"/><circle cx="128" cy="74" r="6" fill="#f9cdd2"/>',
    nose: '<path d="M90 68q10-7 20 0-10 13-20 0z" fill="#f5a33c"/>', mouth: null,
  },
  duck: {
    label: "Duck", sound: "Quack", main: "#ffd34d", dark: "#eab52c", light: "#ffeaa3", feet: "#f28a2e",
    tail: '<path d="M140 104c16-4 24-16 26-22 8 14 0 36-22 40z" fill="#eab52c"/>',
    ears: '<path d="M98 28c-10-8-6-20 2-22-2 8 4 8 6 2 6 6 2 16-4 20z" fill="#eab52c"/>',
    marks: '<circle cx="66" cy="74" r="7" fill="#ffb36b"/><circle cx="134" cy="74" r="7" fill="#ffb36b"/>',
    nose: '<path d="M80 74q20-14 40 0-4 12-20 12t-20-12z" fill="#f28a2e"/><path d="M82 75q18 5 36 0" stroke="#c96a16" stroke-width="2" fill="none"/>', mouth: null,
  },
  axolotl: {
    label: "Axolotl", sound: "Blub", main: "#ffb7c9", dark: "#f07f9f", light: "#ffe3ea", eyes: [70, 130, 62, 6], mouth: "wide",
    tail: '<path d="M138 128c26 8 44-8 42-30-14 0-34 8-46 20z" fill="#ff9db6"/>',
    ears: '<g stroke="#f07f9f" stroke-width="9" stroke-linecap="round"><path d="M60 48 36 30M54 62 26 58M58 76 32 86M140 48l24-18M146 62l28-4M142 76l26 10"/></g>',
    head: '<ellipse cx="100" cy="64" rx="50" ry="35" fill="#ffb7c9"/>',
    marks: '<circle cx="64" cy="76" r="7" fill="#ff93ad"/><circle cx="136" cy="76" r="7" fill="#ff93ad"/>', nose: "",
  },
};

function drawPet(species) {
  const pet = SPECIES[species] || SPECIES.cat;
  const [left, right, y, size] = pet.eyes || [80, 120, 60, 6];
  const line = `stroke="${INK}" stroke-width="3.5" fill="none" stroke-linecap="round"`;
  const both = (draw) => draw(left) + draw(right);
  const mouthY = typeof pet.mouth === "number" ? pet.mouth : 77;
  const mouth = pet.mouth === null ? "" : pet.mouth === "wide"
    ? `<path d="M76 78q24 14 48 0" ${line}/>`
    : `<path d="M100 ${mouthY}q-5 8-11 3M100 ${mouthY}q5 8 11 3" stroke="${INK}" stroke-width="2.5" fill="none" stroke-linecap="round"/>`;
  return `<svg class="critter" data-mood="calm" viewBox="0 -22 200 172" aria-hidden="true">
    <g class="tail">${pet.tail || ""}</g>
    <g class="body">${pet.body || `<ellipse cx="100" cy="114" rx="46" ry="31" fill="${pet.main}"/><ellipse cx="100" cy="122" rx="25" ry="20" fill="${pet.light}"/>`}</g>
    <g class="head">${pet.ears || ""}${pet.head || `<ellipse cx="100" cy="62" rx="46" ry="37" fill="${pet.main}"/>`}${pet.marks || ""}
      <g class="eyes" data-for="calm work music" fill="${INK}">${both((x) => `<ellipse cx="${x}" cy="${y}" rx="${size}" ry="${size * 1.3}"/><circle cx="${x + 2}" cy="${y - 3}" r="2" fill="#fff"/>`)}</g>
      <path data-for="sleep" d="${both((x) => `M${x - 7} ${y + 1}q7 6 14 0`)}" ${line}/>
      <path data-for="happy" d="${both((x) => `M${x - 7} ${y + 3}q7-9 14 0`)}" ${line}/>
      <path data-for="hot" d="m${left - 6} ${y - 4} 12 5-12 5M${right + 6} ${y - 4}l-12 5 12 5" ${line}/>
      ${pet.nose}${mouth}
      <g data-for="music"><path d="M54 60a46 44 0 0 1 92 0" stroke="#7f9cf5" stroke-width="7" fill="none"/><rect x="45" y="50" width="14" height="26" rx="7" fill="#5a78e0"/><rect x="141" y="50" width="14" height="26" rx="7" fill="#5a78e0"/></g>
      <path data-for="hot" d="M152 26q9 13 0 18-9-5 0-18z" fill="#7cc8f5"/></g>
    <g data-for="work"><path d="M66 108h68l7 32H59z" fill="#d8d3cd"/><circle cx="100" cy="124" r="5" fill="#a39a90"/></g>
    <g class="paws" fill="${pet.feet || pet.light}"><ellipse class="paw" cx="82" cy="141" rx="13" ry="7"/><ellipse class="paw" cx="118" cy="141" rx="13" ry="7"/></g>
    <text data-for="sleep" x="152" y="28" fill="currentColor" font-size="24" font-weight="700">z<tspan dy="-12" font-size="17">z</tspan></text>
    <text data-for="music" x="164" y="32" fill="currentColor" font-size="26">♪</text>
  </svg>`;
}

// --- Living on the panel ---
// Pets either stay in their widget, or explore: they walk along the tops of widgets and jump between them.
const stage = document.createElement("div");
stage.className = "stage";
const walkers = new Map();  // pet id -> { element, x, y, ledge, mood, ... }
const still = matchMedia("(prefers-reduced-motion: reduce)");
let petLife = "home";       // "explore", "home" or "still"
let homes = 0;              // how many pets there were last time
let onPet = () => {};       // set by the page
let petInterest = () => null;  // set by the page: the widget worth looking at right now, if any

// What each kind likes to do. Bigger numbers happen more often. Pace is pixels a second.
const NATURE = {
  cat: { stroll: 3, jump: 4, nap: 4, visit: 1, pace: 60 }, capybara: { stroll: 2, jump: 1, nap: 6, visit: 3, pace: 32 },
  dog: { stroll: 4, jump: 3, nap: 1, visit: 5, pace: 85 }, bunny: { stroll: 2, jump: 6, nap: 2, visit: 2, pace: 80 },
  frog: { stroll: 1, jump: 7, nap: 2, visit: 1, pace: 50 }, penguin: { stroll: 5, jump: 2, nap: 2, visit: 3, pace: 40 },
  duck: { stroll: 4, jump: 2, nap: 1, visit: 5, pace: 55 }, axolotl: { stroll: 3, jump: 3, nap: 4, visit: 2, pace: 38 },
};

function showPets(pets) {
  for (const [id, walker] of walkers) {
    if (!pets.some((pet) => pet.id === id)) {
      clearTimeout(walker.timer);
      walker.element.remove();
      walkers.delete(id);
    }
  }
  pets.forEach((pet) => {
    let walker = walkers.get(pet.id);
    if (!walker) {
      const element = document.createElement("button");
      element.type = "button";
      element.className = "walker";
      element.innerHTML = '<span class="bubble" hidden></span><span class="figure"></span><span class="name"></span>';
      element.addEventListener("click", () => onPet(pet.id));
      walker = { id: pet.id, element, x: 0, y: 0, place: .5, ledge: null, mood: "calm", nap: false };
      walkers.set(pet.id, walker);
      stage.append(element);
      think(walker, 1500 + Math.random() * 3000);
    }
    if (walker.species !== pet.species) {
      walker.species = pet.species;
      walker.element.querySelector(".figure").innerHTML = drawPet(pet.species);
      showMood(walker);
    }
    walker.element.querySelector(".name").textContent = pet.name;
    walker.element.setAttribute("aria-label", `Pet ${pet.name} the ${SPECIES[pet.species]?.label.toLowerCase()}`);
  });
  if (walkers.size !== homes) {  // someone moved in or out: spread out evenly
    homes = walkers.size;
    [...walkers.values()].forEach((walker, i) => { walker.place = homes > 1 ? i / (homes - 1) : .5; });
    settle();
  }
}

function setPetLife(life) {
  petLife = life;
  for (const walker of walkers.values()) {
    walker.nap = false;
    walker.ledge = null;
    showMood(walker);
    think(walker, 800 + Math.random() * 3000);
  }
  settle();
}

const petSize = () => walkers.values().next().value?.element.offsetWidth || 0;
const petHeight = () => walkers.values().next().value?.element.offsetHeight || 0;
function ledges(onlyVisible = true) {  // the tops of widgets, measured on the page
  const width = petSize(), height = petHeight(), top = stage.getBoundingClientRect().top;
  const list = [...document.querySelectorAll("#grid > .tile:not(.full)")].map((tile) => {
    const box = tile.getBoundingClientRect();
    return { tile, left: box.left + 10, room: Math.max(0, box.width - width - 20), y: box.top - top - height + 14, seen: box.top > height && box.top < innerHeight - 30 };
  });
  const seen = list.filter((ledge) => ledge.seen);
  return onlyVisible && seen.length ? seen : list;
}
function stand(walker, x, y) {  // be somewhere right away
  walker.element.getAnimations().forEach((animation) => animation.cancel());
  Object.assign(walker, { x, y });
  walker.element.classList.remove("walking");
  walker.element.style.transform = `translate(${x}px, ${y}px)`;
}
function settle() {  // put everyone back in place, for example after widgets moved
  stage.style.setProperty("--most", petLife === "explore" ? "78px" : `${stage.clientWidth / Math.max(1, walkers.size)}px`);
  if (!stage.isConnected || !walkers.size) return;
  const all = petLife === "explore" ? ledges() : [];
  [...walkers.values()].forEach((walker, i) => {
    if (petLife !== "explore" || !all.length) {
      stand(walker, walker.place * Math.max(0, stage.clientWidth - petSize()), 0);
      return;
    }
    const ledge = ledges(false).find(({ tile }) => tile === walker.ledge) || all[i % all.length];
    walker.ledge = ledge.tile;
    stand(walker, ledge.left + walker.place * ledge.room, ledge.y);
  });
}

function travel(walker, frames, seconds, look, done) {
  const from = walker.x, [x, y] = frames.at(-1);
  walker.element.classList.toggle("left", x < from);
  walker.element.classList.add(look);
  const animation = walker.element.animate(frames.map(([x, y]) => ({ transform: `translate(${x}px, ${y}px)` })),
    { duration: seconds * 1000, easing: "linear", fill: "none" });
  Object.assign(walker, { x, y });
  walker.element.style.transform = `translate(${x}px, ${y}px)`;
  animation.onfinish = () => { walker.element.classList.remove(look); done?.(); };
  animation.oncancel = () => walker.element.classList.remove(look);
}
function walkTo(walker, x, done) {
  const seconds = Math.abs(x - walker.x) / (NATURE[walker.species]?.pace || 50);
  if (seconds < .15) done?.();
  else travel(walker, [[walker.x, walker.y], [x, walker.y]], seconds, "walking", done);
}
function jumpTo(walker, x, y, done) {
  const far = Math.hypot(x - walker.x, y - walker.y), high = 40 + far * .18, frames = [];
  for (let i = 0; i <= 14; i++) {
    const t = i / 14;  // a curve that goes up, over and down
    frames.push([walker.x + (x - walker.x) * t, walker.y + (y - walker.y) * t - 4 * high * t * (1 - t)]);
  }
  travel(walker, frames, Math.min(1.1, .4 + far / 1100), "jumping", done);
}

function think(walker, wait) {
  clearTimeout(walker.timer);
  if (petLife !== "still") walker.timer = setTimeout(() => decide(walker), wait);
}
function decide(walker) {
  think(walker, 3500 + Math.random() * 6500);
  if (still.matches || document.hidden || !stage.isConnected || document.body.classList.contains("editing")) return;
  if (walker.element.getAnimations().some((animation) => animation.playState === "running")) return;
  const wasNapping = walker.nap;
  walker.nap = false;
  showMood(walker);
  if (petLife === "home") {
    if (walker.mood === "sleep" || walker.mood === "work" || stage.querySelector(".walking")) return;  // take turns
    walker.place = freeSpot(walker, [...walkers.values()].map((other) => other.place));
    walkTo(walker, walker.place * Math.max(0, stage.clientWidth - petSize()));
    return;
  }
  const all = ledges(), here = ledges(false).find(({ tile }) => tile === walker.ledge);
  if (!all.length) return;
  if (!here || !here.seen) { hop(walker, pick(all)); return; }  // scrolled out of sight: catch up
  if (walker.mood === "sleep") { nap(walker); return; }
  const interest = petInterest(), worth = interest && all.find(({ tile }) => tile === interest);
  if (worth && walker.ledge !== interest && Math.random() < .6) { hop(walker, worth); return; }
  const nature = NATURE[walker.species] || NATURE.cat;
  const wishes = Object.entries({ ...nature, pace: 0, nap: wasNapping ? 0 : nature.nap });
  let dice = Math.random() * wishes.reduce((sum, [, weight]) => sum + weight, 0);
  const wish = wishes.find(([, weight]) => (dice -= weight) < 0)?.[0];
  if (wish === "nap") nap(walker);
  else if (wish === "jump") hop(walker, pick(all.filter(({ tile }) => tile !== walker.ledge)) || here);
  else if (wish === "visit") {
    const friend = pick([...walkers.values()].filter((other) => other !== walker && all.some(({ tile }) => tile === other.ledge)));
    if (friend) hop(walker, all.find(({ tile }) => tile === friend.ledge), friend);
  } else stroll(walker, here);
}
const pick = (list) => list[Math.floor(Math.random() * list.length)];
function freeSpot(walker, taken) {  // of a few random spots, the one furthest from everybody else
  let best = Math.random(), space = -1;
  for (let i = 0; i < 6; i++) {
    const spot = Math.random(), gap = Math.min(1, ...taken.map((place) => Math.abs(place - spot)));
    if (gap > space) [best, space] = [spot, gap];
  }
  return best;
}
const neighbours = (walker, tile) => [...walkers.values()].filter((other) => other !== walker && other.ledge === tile).map((other) => other.place);
function stroll(walker, ledge) {
  walker.place = freeSpot(walker, neighbours(walker, ledge.tile));
  walkTo(walker, ledge.left + walker.place * ledge.room);
}
function hop(walker, ledge, friend) {
  if (ledge.tile === walker.ledge) { stroll(walker, ledge); return; }
  const taken = neighbours(walker, ledge.tile);
  walker.ledge = ledge.tile;
  walker.place = friend && ledge.room ? Math.min(1, Math.max(0, friend.place + (friend.place > .5 ? -1 : 1) * petSize() / ledge.room)) : freeSpot(walker, taken);
  jumpTo(walker, ledge.left + walker.place * ledge.room, ledge.y, friend && (() => { say(walker); setTimeout(() => say(friend), 700); }));
}
function nap(walker) {
  walker.nap = true;
  showMood(walker);
  think(walker, 9000 + Math.random() * 12000);
}

function showMood(walker) {
  const figure = walker.element.querySelector("svg");
  if (figure && !walker.happy) figure.dataset.mood = walker.nap && walker.mood === "calm" ? "sleep" : walker.mood;
}
function setMood(mood) {
  for (const walker of walkers.values()) {
    if (walker.mood === mood) continue;
    walker.mood = mood;
    showMood(walker);
  }
}
function say(walker, seconds = 1.8) {
  const bubble = walker.element.querySelector(".bubble");
  bubble.textContent = SPECIES[walker.species]?.sound || "Purr";
  bubble.hidden = false;
  clearTimeout(walker.quiet);
  walker.quiet = setTimeout(() => { bubble.hidden = true; }, seconds * 1000);
}
function petReacts(id) {
  const walker = walkers.get(id);
  if (!walker) return;
  walker.nap = false;
  walker.happy = true;
  walker.element.querySelector("svg").dataset.mood = "happy";
  say(walker, 2.2);
  const heart = document.createElement("span");
  heart.className = "heart";
  heart.textContent = "♥";
  heart.style.left = `${30 + Math.random() * 35}%`;
  walker.element.append(heart);
  setTimeout(() => heart.remove(), 1100);
  clearTimeout(walker.calm);
  walker.calm = setTimeout(() => { walker.happy = false; showMood(walker); }, 2200);
}
let settling = 0;
new ResizeObserver(() => { clearTimeout(settling); settling = setTimeout(settle, 120); }).observe(stage);
