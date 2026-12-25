// Plays showcase/site/app.js against a small fake browser with a hand-driven clock.
// Run: node --test tests/showcase.test.mjs
import assert from "node:assert/strict";
import {readFileSync} from "node:fs";
import {beforeEach, test} from "node:test";
import {fileURLToPath} from "node:url";
import vm from "node:vm";

const APP = new URL("../showcase/site/app.js", import.meta.url);
const SOURCE = readFileSync(fileURLToPath(APP), "utf-8");
const RAD = Math.PI / 180;

function element(id) {
  const classes = new Set(), listeners = {};
  return {
    id, listeners, style: {}, dataset: {}, children: [], textContent: "", innerHTML: "", hidden: false, disabled: false, clientWidth: 1200, clientHeight: 800,
    classList: {add: c => classes.add(c), remove: c => classes.delete(c), toggle: (c, on) => (on ? classes.add(c) : classes.delete(c)), contains: c => classes.has(c)},
    addEventListener: (type, fn) => { listeners[type] = fn; },
    appendChild(child) { this.children.push(child); },
    getBoundingClientRect: () => ({left: 600, top: 700, width: 64, height: 64}),
    setPointerCapture() {}, focus() { this.focused = true; },
  };
}
// the bars are the only markup the page reads back
function barList(id) {
  const el = element(id);
  Object.defineProperty(el, "innerHTML", {set(html) {
    el.children = [...html.matchAll(/data-k="([^"]*)"/g)].map(([, k]) => {
      const fill = element("u");
      return {dataset: {k}, querySelector: () => fill, lastChild: element("value")};
    });
  }});
  return el;
}
// orthographic projection, enough of d3-geo for the page
function orthographic() {
  let centre = [0, 0], scale = 1, rotate = [0, 0];
  const p = ([lon, lat]) => {
    const l = (lon + rotate[0]) * RAD, a = lat * RAD, b = -rotate[1] * RAD;
    return [centre[0] + scale * Math.cos(a) * Math.sin(l), centre[1] - scale * (Math.sin(a) * Math.cos(b) - Math.cos(a) * Math.sin(b) * Math.cos(l))];
  };
  return Object.assign(p, {
    clipAngle: () => p, precision: () => p,
    translate: v => { centre = v; return p; }, scale: v => { scale = v; return p; }, rotate: v => { rotate = v; return p; },
  });
}
const geoDistance = ([a, b], [c, d]) =>
  Math.acos(Math.min(1, Math.sin(b * RAD) * Math.sin(d * RAD) + Math.cos(b * RAD) * Math.cos(d * RAD) * Math.cos((a - c) * RAD)));

const sale = (id, store, ts = "2025-01-06 09:00:00") => [id, ts, "Mug", "1", "10.00", store, true, null];
const snapshot = (orders, extra = {}) => ({orders, revenue: orders * 10, basket: 10, best: ["Mug", orders], categories: [["Kitchen", orders * 10]], ...extra});
const totals = (n, rejects) => ({bronze: [n + rejects, n + rejects], silver: [n, n], rejects: [rejects, rejects], events: [n, n], fact_rows: [n, n]});
const WEEK_1 = {
  week: "2025-01-06",
  rows: [
    sale("T2", "Paris", "2025-01-07 09:00:00"), sale("T1", "Paris"), sale("T3", "Lima"),
    [null, "2025-01-06 10:00:00", "Mug", "1", "10.00", "Paris", true, "valid_id"],
    ["T9", "2025-01-06 10:00:00", "Mug", "1", "10.00", "<b>Atlantis", false, "known_store"],
  ],
  layers: totals(3, 2), revenue: 30, regions: [["Europe", 20], ["South America", 10]], categories: [["Kitchen", 30]],
  top_stores: [["Paris", 20], ["Lima", 10]], reasons: [["known_store", 1], ["valid_id", 1]],
  stores: {Paris: snapshot(2, {rejected: 1, reasons: [["valid_id", 1]]}), Lima: snapshot(1)},
};
const WEEK_2 = {
  ...WEEK_1, week: "2025-01-13", rows: [sale("T4", "Paris", "2025-01-13 09:00:00")],
  layers: {bronze: [1, 6], silver: [1, 4], rejects: [0, 2], events: [1, 4], fact_rows: [1, 4]}, revenue: 40,
  stores: {...WEEK_1.stores, Paris: snapshot(3, {rejected: 1, reasons: [["valid_id", 1]]})},
};
const INDEX = {
  stores: [
    {name: "Paris", lon: 2.35, lat: 48.86, region: "Europe"}, {name: "Lima", lon: -77.04, lat: -12.05, region: "South America"},
    {name: "Tokyo", lon: 139.7, lat: 35.7, region: "Asia"}, {name: "Versailles", lon: 2.4, lat: 48.8, region: "Europe"},
  ],
  batches: ["w1.json", "w2.json"], top_revenue: 30, tables: {bronze: 6, validated: 4, silver: 4, events: 4, fact_rows: 4, rejects: 2},
};

let page;
async function open({files = {}, still = false, width = 1200} = {}) {
  const served = {"land.json": {objects: {}}, "data/index.json": INDEX, "data/w1.json": WEEK_1, "data/w2.json": WEEK_2, ...files};
  const els = {}, listeners = {}, drawn = [], timers = [], frames = [];
  const get = id => (els[id] ??= id.startsWith("b-") ? barList(id) : element(id));
  const canvas = new Proxy({}, {
    get: (t, k) => k === "measureText" ? s => ({width: s.length * 7}) : k in t ? t[k] : (...args) => { drawn.push([k, args, t.fillStyle]); },
    set: (t, k, v) => { t[k] = v; return true; },
  });
  get("globe").getContext = () => canvas;
  get("tbl").tBodies = [element("tbody")];
  get("insp-body").children = [element("title"), element("stats")];
  const nodes = {}, card = element("card");
  const clock = {now: 0};
  const context = vm.createContext({
    console, Promise, clock,
    document: {
      getElementById: get, createElement: element, querySelectorAll: () => [card],
      querySelector: sel => { const n = (nodes[sel] ??= element(sel)); n.querySelector = () => (n.label ??= element("span")); return n; },
    },
    performance: {now: () => clock.now},
    setTimeout: (fn, ms) => timers.push([clock.now + ms, fn]),
    requestAnimationFrame: fn => frames.push(fn),
    matchMedia: () => ({matches: still}),
    fetch: async path => ({ok: path in served, status: path in served ? 200 : 404, json: async () => served[path]}),
    addEventListener: (type, fn) => { listeners[type] = fn; },
    IntersectionObserver: class { constructor(fn) { this.fn = fn; } observe(el) { this.fn([{isIntersecting: false, target: el}]); this.fn([{isIntersecting: true, target: el}]); } },
    d3: {geoOrthographic: orthographic, geoDistance, geoContains: (_, [lon, lat]) => Math.abs(lon) < 20 && Math.abs(lat) < 20},
    topojson: {feature: () => ({})},
    innerWidth: width, innerHeight: 800, scrollY: 0, devicePixelRatio: 2,
    scrollTo: ({top}) => { context.scrollY = top; },
  });
  const settle = async () => { for (let i = 0; i < 20; i++) await null; };
  const advance = async (ms, step = 50) => {
    for (const end = clock.now + ms; clock.now < end;) {
      clock.now += step;
      for (const timer of timers.filter(t => t[0] <= clock.now)) { timers.splice(timers.indexOf(timer), 1); timer[1](); }
      frames.splice(0).forEach(fn => fn());
      await settle();
    }
  };
  vm.runInContext(SOURCE, context, {filename: APP.href});
  await settle();
  page = {context, els, get, nodes, listeners, drawn, advance, clock, card, read: code => vm.runInContext(code, context)};
  return page;
}
const text = id => page.get(id).textContent;
const label = stage => page.nodes[`.node[data-s=${stage}]`].label.textContent;
const pointer = (type, x, y, extra = {}) =>
  page.get("globe").listeners[type]({clientX: x, clientY: y, pointerId: 1, pointerType: "mouse", preventDefault() {}, ...extra});
async function play() { page.get("go").onclick(); await page.advance(5000); }
/** Turn the globe to a store and return where it is on the screen. */
async function face(name) {
  page.read(`tween = null; vel = [0, 0]; idleAt = 1e12; rot = [-byName["${name}"].lon, -byName["${name}"].lat, 0]`);
  await page.advance(50);
  return page.read(`[byName["${name}"]._x, byName["${name}"]._y]`);
}
async function click(x, y, extra) { pointer("pointerdown", x, y, extra); pointer("pointerup", x, y, extra); await page.advance(2500); }

beforeEach(() => open());

test("starts on the globe with the lineage counts and nothing replayed", async () => {
  await page.advance(2000);
  assert.equal(page.get("go").disabled, false);
  assert.equal(page.get("restart").hidden, true);
  assert.match(page.get("lineage").innerHTML, /pulse_transactions_validated<\/code><strong>4</);
  assert.match(page.get("lineage").innerHTML, /gold_pulse_rejects<\/code><strong>2</);
  assert.equal(text("k-bronze"), "0");
  assert.ok(page.card.classList.contains("in"));
});

test("a replayed week ends on exactly the exported totals", async () => {
  await play();
  assert.deepEqual(["bronze", "silver", "rejects", "revenue"].map(k => text("k-" + k)), ["5", "3", "2", "€30"]);
  assert.deepEqual(page.get("b-top_stores").children.map(c => [c.dataset.k, c.lastChild.textContent]), [["Paris", "€20"], ["Lima", "€10"]]);
  assert.deepEqual(["volume", "bronze", "silver", "gold"].map(label), ["week 1", "+5", "+3, 2 rejected", "+3"]);
  assert.equal(text("dashmeta"), "week 1 of 2");
  assert.equal(page.context.scrollY, 0);
});

test("totals move while rows are in the air", async () => {
  page.get("go").onclick();
  await page.advance(1800);
  const midway = Number(text("k-revenue").slice(1));
  assert.ok(midway > 0 && midway < 30, `revenue was ${midway}`);
  assert.equal(page.get("go").disabled, true);
  page.get("go").onclick(); page.get("restart").onclick();
  await page.advance(4000);
  assert.equal(text("k-revenue"), "€30");
});

test("the table lists rejected rows first, marks the bad cell and escapes values", async () => {
  await play();
  const rows = page.get("tbl").tBodies[0].innerHTML.split("<tr").slice(1);
  assert.match(rows[0], /class="bad" title="transaction_id is null"><span class="null">null/);
  assert.match(rows[1], /class="bad" title="no such store">&lt;b&gt;Atlantis/);
  assert.match(rows[2], /✓ kept/);
});

test("rejected rows are drawn in red, kept rows never", async () => {
  page.get("go").onclick();
  await page.advance(3500);
  assert.ok(page.drawn.some(([op, , fill]) => op === "fill" && fill === "#ff5a4f"));
  await open({files: {"data/w1.json": WEEK_2}});
  page.get("go").onclick();
  await page.advance(3500);
  assert.ok(!page.drawn.some(([op, , fill]) => op === "fill" && fill === "#ff5a4f"));
});

test("+ stops after the last week and the arrow starts over", async () => {
  await play();
  await play();
  assert.equal(text("k-revenue"), "€40");
  assert.equal(page.get("go").disabled, true);
  page.get("restart").onclick();
  await page.advance(5000);
  assert.equal(text("dashmeta"), "week 1 of 2");
  assert.equal(text("k-revenue"), "€30");
});

test("clicking a store shows its totals, latest rows and last reject", async () => {
  await play();
  await click(...await face("Paris"));
  const card = page.get("insp-body").innerHTML;
  assert.match(card, /<h3>Paris<\/h3>.*48\.86° N, 2\.35° E/);
  assert.match(card, /Sales<\/small><strong>2<.*Revenue<\/small><strong>€20<[^]*€10\.00<.*Rejected rows<\/small><strong>1</);
  assert.match(card, /T2<\/td><td>01-07[^]*T1<\/td><td>01-06/);
  assert.match(card, /valid_id <span class="dim">×1[^]*null<\/span><\/code> transaction_id is null/);
  assert.equal(page.get("insp").style.pointerEvents, "auto");
  page.listeners.keydown({key: "a"});
  page.listeners.keydown({key: "Escape"});
  await page.advance(2500);
  assert.equal(page.get("insp").style.visibility, "hidden");
});

test("an open card updates when the store's last row lands", async () => {
  await click(...await face("Paris"));
  assert.match(page.get("insp-body").innerHTML, /No rows have reached this store yet/);
  await play();
  assert.match(page.get("insp-body").innerHTML, /Sales<\/small><strong>2</);
  assert.equal(page.context.scrollY, 0);
});

test("the arrow opens the details from the first visit and hides while a store is open", async () => {
  const arrow = page.get("chev").classList;
  assert.ok(arrow.contains("show"));
  await click(...await face("Paris"));
  assert.ok(!arrow.contains("show"));
  page.listeners.keydown({key: "Escape"});
  assert.ok(arrow.contains("show"));
  page.get("chev").onclick();
  assert.equal(page.context.scrollY, 800 * .92);
  assert.ok(page.get("details").focused);
  page.listeners.scroll();
  assert.ok(!arrow.contains("show"));
});

test("a click on the empty globe or a drag closes the card", async () => {
  const paris = await face("Paris");
  await click(...paris);
  await click(5, 5);
  assert.equal(page.read("insp"), null);
  await click(...await face("Paris"), {pointerType: "touch"});
  assert.equal(page.read("insp.name"), "Paris");
  const before = page.read("rot[0]");
  pointer("pointerdown", 100, 100); pointer("pointermove", 102, 100); pointer("pointermove", 200, 130); pointer("pointercancel", 200, 130);
  assert.equal(page.read("insp"), null);
  assert.ok(page.read("rot[0]") > before);
  assert.equal(page.read("dragging"), false);
});

test("hovering a store shows a tooltip and its label", async () => {
  await play();
  const [x, y] = await face("Paris");
  pointer("pointermove", x, y);
  assert.match(page.get("tip").innerHTML, /<b>Paris<\/b>, Europe<br>2 sales, €20/);
  page.drawn.length = 0;
  await page.advance(3000);
  assert.deepEqual([...new Set(page.drawn.filter(d => d[0] === "fillText").map(d => d[1][0]))], ["Paris"]);
  const [tx, ty] = await face("Tokyo");
  pointer("pointermove", tx, ty);
  assert.match(page.get("tip").innerHTML, /0 sales, €0/);
  pointer("pointermove", 5, 5);
  assert.equal(page.get("tip").style.display, "none");
  pointer("pointerleave", 5, 5);
  assert.equal(page.read("hoverSt"), null);
});

test("overlapping labels show only the store with more revenue", async () => {
  await play();
  await face("Paris");
  page.read("for (const st of STORES) st.hot = clock.now");
  page.drawn.length = 0;
  await page.advance(50);
  const labels = page.drawn.filter(d => d[0] === "fillText").map(d => d[1][0]);
  assert.ok(labels.includes("Paris") && !labels.includes("Versailles"), labels.join());
});

test("scrolling past the globe closes the card and frees the page for clicks", async () => {
  await click(...await face("Paris"));
  page.context.scrollY = 700;
  page.listeners.scroll();
  assert.equal(page.read("insp"), null);
  assert.equal(page.get("globe").style.pointerEvents, "none");
  const zoom = page.read("zoom");
  pointer("wheel", 0, 0, {ctrlKey: true, deltaY: -1});
  assert.equal(page.read("zoom"), zoom);
});

/** Scroll over the globe and say whether the page was kept from scrolling. */
function wheel(deltaY, extra) {
  let held = false;
  pointer("wheel", 600, 300, {deltaY, preventDefault() { held = true; }, ...extra});
  return held;
}

test("scrolling zooms in and out within limits and never moves the page", async () => {
  await page.advance(500);
  assert.ok(wheel(-100));
  await page.advance(1000);
  const closer = page.read("zoom");
  assert.ok(closer > 1.1 && closer < 1.4, `zoom was ${closer}`);
  for (let i = 0; i < 40; i++) wheel(-100);
  await page.advance(2000);
  assert.ok(Math.abs(page.read("zoom") - 4) < .01);
  for (let i = 0; i < 40; i++) wheel(100);
  await page.advance(2000);
  assert.ok(Math.abs(page.read("zoom") - .7) < .01);
});

test("trackpad steps, pinches and line-based wheels zoom at a similar rate", async () => {
  await page.advance(500);
  const factor = (delta, extra) => { page.read("zoom = zoomT = 1"); wheel(delta, extra); return page.read("zoomT"); };
  const notch = factor(-100);
  assert.ok(factor(-4) < 1.02);
  assert.ok(factor(-4, {ctrlKey: true}) < notch);
  assert.ok(factor(-100, {ctrlKey: true}) < 1.3);
  assert.ok(Math.abs(factor(-3, {deltaMode: 1}) - notch) < .02);
});

test("scrolling out of a store closes its card and leaves from the current zoom", async () => {
  await click(...await face("Paris"));
  assert.ok(Math.abs(page.read("zoom") - 2.6) < .01);
  wheel(-100);
  assert.equal(page.read("insp.name"), "Paris");
  await page.advance(1000);
  const from = page.read("zoom");
  wheel(100);
  assert.equal(page.read("insp"), null);
  await page.advance(50);
  assert.ok(page.read("zoom") < from && page.read("zoom") > from * .9);
  for (let i = 0; i < 6; i++) wheel(100);
  await page.advance(2000);
  assert.ok(page.read("zoom") < 1.2);
});

test("scrolling takes the zoom over from the flight to a store", async () => {
  const [x, y] = await face("Paris");
  pointer("pointerdown", x, y); pointer("pointerup", x, y);
  await page.advance(500);
  const from = page.read("zoom");
  wheel(100);
  await page.advance(2000);
  assert.ok(page.read("zoom") < from, `${page.read("zoom")} is not below ${from}`);
});

test("the scroll that brings the page back to the globe does not zoom it", async () => {
  page.listeners.scroll();
  assert.ok(!wheel(-100));
  await page.advance(150);
  assert.ok(!wheel(-100));
  await page.advance(250);
  assert.equal(page.read("zoom"), 1);
  assert.ok(wheel(-100));
});

test("two fingers zoom the globe, and lifting them is not a click", async () => {
  const [x, y] = await face("Paris"), finger = (type, id, px) => pointer(type, px, y, {pointerId: id, pointerType: "touch"});
  finger("pointerdown", 1, x); finger("pointerdown", 2, x + 100);
  finger("pointermove", 2, x + 200);
  await page.advance(2000);
  assert.ok(Math.abs(page.read("zoom") - 2) < .01);
  finger("pointerup", 2, x + 200); finger("pointermove", 1, x + 1); finger("pointerup", 1, x);
  assert.equal(page.read("insp"), null);
  let held = 0;
  const touch = n => page.get("globe").listeners.touchmove({touches: {length: n}, cancelable: true, preventDefault() { held++; }});
  touch(1); assert.equal(held, 0);
  touch(2); assert.equal(held, 1);
});

test("a phone gets the card without the leader line, and reduced motion stops the idle spin", async () => {
  await open({width: 390, still: true});
  const before = page.read("rot[0]");
  await page.advance(3000);
  assert.equal(page.read("rot[0]"), before);
  await click(...await face("Paris"));
  assert.match(page.get("insp").style.transform, /^translateY/);
  assert.equal(page.read("shiftT"), 0);
});

test("a week that cannot load leaves the page usable", async () => {
  page.context.fetch = async () => ({ok: false, status: 503});
  await play();
  assert.equal(text("tablemeta"), "could not load the week (data/w1.json: 503)");
  assert.equal(page.get("go").disabled, false);
  assert.equal(text("k-bronze"), "0");
});

test("missing data is reported on the page", async () => {
  const index = {};
  Object.defineProperty(index, "stores", {get() { throw new Error("broken index"); }});
  await open({files: {"data/index.json": index}});
  assert.equal(text("tablemeta"), "could not load the data (broken index)");
});

const SHOWN = ["bronze", "silver", "rejects", "revenue"];
const shown = () => SHOWN.map(k => text("k-" + k));
const setSpeed = x => page.get("speeds").onchange({target: {value: String(x)}});
const press = (target = {}, extra = {}) => page.listeners.keydown({key: " ", target, preventDefault() {}, ...extra});

test("live play sends each sale off at its own time and shows the date", async () => {
  page.get("play").onclick();
  await page.advance(1500);   // Monday 08:24, before the first sale at 09:00
  assert.equal(page.read("landed"), 0);
  assert.match(text("clock"), /Mon.*6 Jan 2025.*08:/);
  await page.advance(1700);   // Monday evening: two sales and two rejects are in, T2 leaves on Tuesday
  assert.equal(page.read("flights.filter(f => !f.counted).map(f => f.row.id).join()"), "T2");
  assert.equal(page.get("go").disabled, true);
});

test("rows with a broken or foreign timestamp still land within their week", async () => {
  const stray = (id, ts) => [id, ts, "Mug", "1", "10.00", "Paris", true, "valid_time"];
  await open({files: {"data/w1.json": {...WEEK_1, rows: [...WEEK_1.rows, stray("S1", "yesterday"), stray("S2", "2025-13-45 99:00:00"), stray("S3", "2031-01-01 00:00:00"), stray("S4", null)]}}});
  page.get("play").onclick();
  await page.advance(29900);
  assert.equal(text("dashmeta"), "week 1 of 2");
  assert.equal(page.read("landed"), 9);
});

for (const speed of [1, 10]) test(`live play at ${speed}× reaches every week's exported totals and stops after the last`, async () => {
  setSpeed(speed);
  page.get("play").onclick();
  await page.advance(29500 / speed);
  assert.deepEqual(shown(), ["5", "3", "2", "€30"]);
  await page.advance(1500 / speed + 100);
  assert.equal(text("dashmeta"), "week 2 of 2");
  assert.match(text("clock"), /13 Jan/);
  await page.advance(30000 / speed);
  assert.deepEqual(shown(), ["6", "4", "2", "€40"]);
  assert.equal(page.get("play").disabled, true);
  page.get("restart").onclick();
  await page.advance(200);
  assert.equal(text("dashmeta"), "week 1 of 2");
  assert.ok(page.get("play").classList.contains("playing"));
});

test("pause stops the date and new departures, but rows in the air still land", async () => {
  page.get("play").onclick();
  await page.advance(2000);   // the Monday rows are in the air, T2 leaves on Tuesday
  press();
  const clock = () => page.read("replayNow") + text("clock"), before = clock();
  assert.equal(page.read("landed"), 0);
  await page.advance(5000);
  assert.equal(clock(), before);
  assert.equal(page.read("landed"), 4);
  assert.equal(page.read("flights.map(f => f.row.id).join()"), "T2");
  press();
  await page.advance(27900);
  assert.deepEqual(shown(), ["5", "3", "2", "€30"]);
});

test("a rejected row finishes its fall while paused", async () => {
  await open({files: {"data/w1.json": {...WEEK_1, rows: WEEK_1.rows.filter(r => r[7])}}});
  page.get("play").onclick();
  await page.advance(2200);
  press();
  assert.equal(page.read("flights.filter(f => f.dur).length"), 2);
  await page.advance(3000);
  assert.equal(page.read("flights.length"), 0);
});

test("changing the speed does not move the clock", async () => {
  page.get("play").onclick();
  await page.advance(1000);
  const before = page.read("replayNow");
  setSpeed(5);
  assert.equal(page.read("replayNow"), before);
  await page.advance(1000);
  assert.equal(page.read("replayNow") - before, 5000);
});

test("a tab that was in the background goes on where it was", async () => {
  page.get("play").onclick();
  await page.advance(1000);
  const before = page.read("replayNow");
  page.clock.now += 60000;
  await page.advance(50);
  assert.equal(page.read("replayNow") - before, 100);
});

test("Space plays and pauses unless another control has the focus", async () => {
  press({closest: () => ({})}); press({}, {repeat: true});
  assert.equal(page.read("phase"), "idle");
  press({closest: () => null});
  assert.equal(page.read("phase"), "play");
});

test("restart and play are safe while a week is still loading", async () => {
  let release;
  const served = page.context.fetch;
  page.context.fetch = path => new Promise(r => { release = () => r(served(path)); });
  page.get("play").onclick();
  const late = release;
  page.context.fetch = served;
  page.get("restart").onclick();
  late();
  await page.advance(5000);
  assert.equal(page.read("week"), 1);
  assert.equal(page.read("launched"), 5);
});

test("a week that fails during live play stops there and can be retried", async () => {
  setSpeed(10);
  const served = page.context.fetch;
  page.context.fetch = async path => path.includes("w2") ? {ok: false, status: 503} : served(path);
  page.get("play").onclick();
  await page.advance(3500);
  assert.equal(text("tablemeta"), "could not load the week (data/w2.json: 503)");
  assert.equal(page.get("play").disabled, false);
  page.context.fetch = served;
  page.get("play").onclick();
  await page.advance(3500);
  assert.deepEqual(shown(), ["6", "4", "2", "€40"]);
});

test("a store opened mid-week says when its totals appear", async () => {
  page.get("play").onclick();
  await page.advance(3200);
  await click(...await face("Paris"));
  assert.match(page.get("insp-body").innerHTML, /Totals appear when the week's last row/);
  await page.advance(4000);
  assert.match(page.get("insp-body").innerHTML, /Sales<\/small><strong>2</);
});
