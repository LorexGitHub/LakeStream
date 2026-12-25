// Replays the exported tables (data/*.json, written by showcase/export.py). No totals are computed here:
// they all come from Databricks, and the page only moves between the snapshot before a week and the one after it.
const $ = id => document.getElementById(id);
// reason -> [what was wrong, index of the table column to mark]
const REASONS = {
  valid_id: ["transaction_id is null", 0],
  valid_time: ["date is not a valid timestamp", 1],
  positive_qty: ["quantity must be above 0", 2],
  amount_math: ["total is not quantity × unit price", 3],
  known_store: ["no such store", 4],
  duplicate: ["repeats a transaction_id, newest file wins", 0],
};
const EMPTY = {layers: {}, revenue: 0, regions: [], categories: [], top_stores: [], reasons: [], stores: {}};
const BLANK_STORE = {h: 0, hot: -1e9, pop: -1e9, due: 0, got: 0, before: null, now: null, lastReject: null, seen: false};
const FLY = 2600;                                  // + launches a whole week within this many ms
const WEEK_MS = 30000, REAL_WEEK = 7 * 864e5;      // live play shows a week in this many ms at 1×
const STILL = matchMedia("(prefers-reduced-motion:reduce)").matches;
const count = n => Math.round(n).toLocaleString("en-US");
const money = n => "€" + count(n);
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;"}[c]));
const orNull = s => s === null ? `<span class="null">null</span>` : esc(s);
async function getJson(path) {
  const res = await fetch(path);
  if (!res.ok) throw new Error(`${path}: ${res.status}`);
  return res.json();
}

// ---------- replay state ----------
let STORES = [], byName = {}, FILES = [], maxRevenue = 1;
let prev = EMPTY, next = EMPTY;   // snapshots before and after the week being replayed
let week = 0, landed = 0, launched = 0, dirty = true, allLanded = () => {};
let phase = "idle";               // idle, step (+ replays one week), play or pause (live)
let live = false, speed = 1, loading = false, session = 0;
const mix = (a, b) => a + (b - a) * (launched ? landed / launched : 1);
const added = (batch, layer) => (batch.layers[layer] || [0, 0])[0];
const total = (batch, layer) => (batch.layers[layer] || [0, 0])[1];
const asRow = ([id, ts, product, qty, amount, store, known, reason]) => ({id, ts, product, qty, amount, store, known, reason});

// ---------- replay clock ----------
// Departures, pipeline stages and the date read this clock, and pause stops it. A row in the air ages by
// flightStep instead, so it still lands after a pause.
let replayNow = 0, flightStep = 0, frameAt = 0, weekStart = 0, waiters = [];
const until = at => new Promise(wake => waiters.push({at, wake}));
const sleep = ms => until(replayNow + ms);
function tick(now) {
  const elapsed = Math.min(100, now - frameAt);   // a background tab gets no frames; do not catch up on return
  frameAt = now;
  flightStep = elapsed * (live ? speed : 1);
  if (phase !== "pause" && !loading) replayNow += flightStep;
}
function wakeWaiters() {
  const due = waiters.filter(w => w.at <= replayNow);
  waiters = waiters.filter(w => w.at > replayNow);
  due.forEach(w => w.wake());
}

// ---------- dashboard ----------
function bars(el, before, after, fmt) {
  const was = Object.fromEntries(before);
  const rows = after.map(([k, v]) => [k, mix(was[k] || 0, v)]), top = Math.max(1e-9, ...rows.map(r => r[1]));
  if ([...el.children].map(c => c.dataset.k).join() !== rows.map(r => r[0]).join())
    el.innerHTML = rows.map(([k]) => `<div class="bar" data-k="${esc(k)}"><span title="${esc(k)}">${esc(k)}</span><i><u></u></i><span></span></div>`).join("");
  rows.forEach(([, v], i) => {
    const c = el.children[i];
    c.querySelector("u").style.width = (v / top * 100).toFixed(1) + "%";
    c.lastChild.textContent = fmt(v);
  });
}
function renderDash() {
  for (const layer of ["bronze", "silver", "rejects"]) $("k-" + layer).textContent = count(mix(total(prev, layer), total(next, layer)));
  $("k-revenue").textContent = money(mix(prev.revenue, next.revenue));
  for (const k of ["regions", "categories", "top_stores"]) bars($("b-" + k), prev[k], next[k], money);
  bars($("b-reasons"), prev.reasons, next.reasons, count);
}

// ---------- raw rows, pipeline, lineage ----------
function renderTable(rows, checked) {
  const cell = (r, i, v) => checked && r.reason && REASONS[r.reason][1] === i
    ? `<td class="bad" title="${esc(REASONS[r.reason][0])}">${orNull(v)}</td>` : `<td>${orNull(v)}</td>`;
  const status = r => !checked ? `<span class="st pending">waiting</span>`
    : r.reason ? `<span class="st dropped">✕ ${esc(r.reason)}</span>` : `<span class="st">✓ kept</span>`;
  $("tbl").className = checked ? "" : "fresh";
  $("tbl").tBodies[0].innerHTML = rows.map((r, i) =>
    `<tr style="--i:${Math.min(i, 14)}">${[r.id, r.ts, r.qty, r.amount, r.store].map((v, j) => cell(r, j, v)).join("")}<td>${status(r)}</td></tr>`).join("");
}
function log(html) {
  const line = document.createElement("div");
  line.innerHTML = html; $("log").appendChild(line); $("log").scrollTop = 1e9;
}
function node(s, state, txt) {
  const n = document.querySelector(`.node[data-s=${s}]`);
  n.className = "node " + state; n.querySelector("span").textContent = txt;
}
function renderLineage(tables) {
  const box = (label, table, key, cls = "") =>
    `<div class="tablebox ${cls}"><small>${label}</small><code>${table}</code><strong>${count(tables[key] || 0)}</strong></div>`;
  $("lineage").innerHTML = [
    box("Bronze, raw rows", "pulse_transactions_bronze", "bronze"),
    box("Silver, rules passed", "pulse_transactions_validated", "validated"),
    box("Silver, one per transaction", "pulse_transactions_silver", "silver"),
    box("Gold, map feed", "gold_pulse_events", "events") + box("Gold, sales fact", "gold_pulse_sales_fact", "fact_rows")
      + box("Gold, rejected rows", "gold_pulse_rejects", "rejects", "bad"),
  ].map(s => `<div class="stage">${s}</div>`).join("");
}

// ---------- replay one week ----------
const atEnd = () => week >= FILES.length;
function setPhase(p) {
  phase = p;
  $("go").disabled = p !== "idle" || atEnd(); $("go").classList.toggle("busy", p === "step");
  $("restart").disabled = p === "step"; $("restart").hidden = !week;
  const button = $("play");
  button.disabled = p === "step" || p === "idle" && atEnd(); button.classList.toggle("playing", p === "play");
  button.title = button.ariaLabel = p === "play" ? "Pause" : "Play the weeks live";
  $("live").hidden = !live;
}
// + sends the rows off evenly; live play sends each one at its own timestamp
const evenly = (row, i, n) => i * FLY / n;
function atTimestamp(row, i, n) {
  const share = (Date.parse(row.ts?.replace(" ", "T") + "Z") - Date.parse(next.week)) / REAL_WEEK;
  return WEEK_MS * (share >= 0 && share < 1 ? share : (i + .5) / n);   // a broken timestamp still gets a place in its week
}
function begin(batch) {
  const rows = batch.rows.map(asRow);
  prev = next; next = batch; landed = 0; launched = rows.length; dirty = true;
  for (const st of STORES) { st.before = st.now; st.due = st.got = 0; }
  for (const r of rows) if (r.known) byName[r.store].due++;
  const done = new Promise(r => { allLanded = r; });
  launch(rows);
  return {done, rejectsFirst: [...rows.filter(r => r.reason), ...rows.filter(r => !r.reason)]};
}
async function showStages(batch, rejectsFirst, done) {
  const plus = layer => "+" + count(added(batch, layer));
  renderTable(rejectsFirst, false);
  $("tablemeta").textContent = `${count(rejectsFirst.length)} rows, rejected ones first`;
  $("pipemeta").textContent = `week of ${batch.week}`; $("dashmeta").textContent = `week ${week} of ${FILES.length}`;
  node("silver", "", ""); node("gold", "", "");
  node("volume", "done", `week ${week}`); node("bronze", "active", "Auto Loader");
  log(`<b>week of ${batch.week}</b>`);
  await sleep(700);
  node("bronze", "done", plus("bronze")); node("silver", "active", "expectations");
  log(`pulse_transactions_bronze ${plus("bronze")}`);
  await sleep(900);
  renderTable(rejectsFirst, true);
  node("silver", "done", `${plus("silver")}, ${count(added(batch, "rejects"))} rejected`); node("gold", "active", "aggregating");
  log(`pulse_transactions_silver ${plus("silver")}, gold_pulse_rejects ${plus("rejects")}`);
  await done;
  node("gold", "done", plus("events"));
  log(`gold_pulse_events ${plus("events")}, gold_pulse_sales_fact ${plus("fact_rows")}`);
}
function fetchWeek(i) {
  const batch = i < FILES.length ? getJson("data/" + FILES[i]) : Promise.resolve();
  batch.catch(() => {});   // reported when the week is played, not when it is fetched ahead
  return batch;
}
async function loadWeek(ahead, mine) {
  loading = true;
  const batch = await ahead.catch(e => e);
  if (mine !== session) return null;   // restarted while loading
  loading = false;
  if (!(batch instanceof Error)) return batch;
  $("tablemeta").textContent = `could not load the week (${batch.message})`;
  return null;
}
async function replayWeek(batch) {
  week++; setPhase(phase);
  const {done, rejectsFirst} = begin(batch);
  await showStages(batch, rejectsFirst, done);
  if (!live) return;
  await until(weekStart + WEEK_MS);
  weekStart += WEEK_MS;
}
// "step" replays one week, "play" goes on to the last one
async function replay(mode) {
  if (phase !== "idle" || atEnd()) return;
  const mine = ++session;
  live = mode === "play"; weekStart = replayNow; setPhase(mode);
  let ahead = fetchWeek(week);
  do {
    const batch = await loadWeek(ahead, mine);
    if (mine !== session) return;
    if (!batch) break;
    if (live) ahead = fetchWeek(week + 1);
    await replayWeek(batch);
  } while (live && !atEnd());
  setPhase("idle");
}
function togglePlay() {
  if (phase === "idle") replay("play");
  else if (phase !== "step") setPhase(phase === "play" ? "pause" : "play");
}
function restart() {
  if (phase === "step") return;
  uninspect(); session++; week = landed = launched = flights.length = 0; waiters = []; loading = false; prev = next = EMPTY; $("log").innerHTML = "";
  for (const st of STORES) Object.assign(st, BLANK_STORE, {latest: []});
  phase = "idle"; replay(live ? "play" : "step");
}
const DATE = new Intl.DateTimeFormat("en-GB", {timeZone: "UTC", weekday: "short", day: "numeric", month: "short", year: "numeric", hour: "2-digit", minute: "2-digit"});
function renderClock() {
  if (!live || !next.week || phase === "idle") return;
  const share = clamp01((replayNow - weekStart) / WEEK_MS);
  $("clock").textContent = DATE.format(Date.parse(next.week) + Math.min(share * REAL_WEEK, REAL_WEEK - 6e4));
}

// ---------- globe ----------
const cv = $("globe"), ctx = cv.getContext("2d"), tip = $("tip");
const BAD = "#ff5a4f", BG = "#0a0a0a";
const proj = d3.geoOrthographic().clipAngle(90).precision(.4);
const lifted = d3.geoOrthographic().clipAngle(null);
const DOTS = [], flights = [];
const t0 = performance.now();
let rot = [60, -20, 0], zoom = 1, zoomT = 1, W = 0, H = 0, vel = [STILL ? 0 : -9, 0], dragging = false, idleAt = 0, hoverSt = null, last = null, downAt = null, scrollP = 0, pagedAt = -1e9;

function fillDots(land) {
  for (let lat = -58; lat <= 78; lat += 1.9) {
    const step = 1.9 / Math.cos(lat * Math.PI / 180);
    for (let lon = -180; lon < 180; lon += step) if (d3.geoContains(land, [lon, lat])) DOTS.push([lon, lat]);
  }
}
function fit() {
  const dpr = Math.min(devicePixelRatio || 1, 2);
  W = cv.clientWidth; H = cv.clientHeight; cv.width = W * dpr; cv.height = H * dpr; ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
}
function showChevron() { $("chev").classList.toggle("show", !insp && scrollP < .05); }
addEventListener("resize", fit);
function onScroll() {
  pagedAt = performance.now();
  scrollP = Math.min(1, scrollY / (innerHeight * .85));
  cv.style.pointerEvents = scrollP > .5 ? "none" : "auto";
  if (scrollP > .5) uninspect();
  showChevron();
}
addEventListener("scroll", onScroll, {passive: true});

const visible = st => d3.geoDistance([st.lon, st.lat], [-rot[0], -rot[1]]) < Math.PI / 2 - .03;
const ease = k => 1 - Math.pow(1 - k, 3);
const clamp01 = k => Math.min(1, Math.max(0, k));

// every row leaves the pressed button and flies toward its store; a row without a known store heads for the globe
function launch(rows) {
  const from = live ? weekStart : replayNow, end = live ? weekStart + WEEK_MS : Infinity, delay = live ? atTimestamp : evenly;
  rows.forEach((row, i) => flights.push({row, st: row.known ? byName[row.store] : null, t0: from + delay(row, i, rows.length), end}));
}
function takeOff(f) {
  const b = $(live ? "play" : "go").getBoundingClientRect(), rate = live ? speed : 1;
  f.from = [b.left + b.width / 2, b.top + b.height / 2];
  // fast playback shortens a flight less than the clock, so it stays visible; it still lands within its week
  f.age = replayNow - f.t0;
  f.dur = Math.min((900 + Math.random() * 300) * Math.sqrt(rate), f.end - f.t0);
}
function land(f) {
  const st = f.st;
  landed++; dirty = true;
  if (st) {
    st.got++;
    if (f.row.reason) st.lastReject = f.row;
    else { st.hot = st.pop = performance.now(); st.latest.push(f.row); }
    if (st.got === st.due) {   // the store's last row is in: show its totals after this week
      st.now = next.stores[st.name];
      st.latest = st.latest.sort((a, b) => a.ts < b.ts ? -1 : 1).slice(-5);
      if (insp === st) renderInspect(st);
    }
  }
  if (landed === launched) allLanded();
}
function spikeHeight(st) {
  let revenue = st.now?.revenue || 0;
  if (st.got < st.due) {
    const before = st.before?.revenue || 0;
    revenue = before + ((next.stores[st.name].revenue || 0) - before) * st.got / st.due;
  }
  return revenue ? .03 + .27 * Math.sqrt(revenue / maxRevenue) : 0;
}

// ---------- inspect ----------
let cardK = 0, insp = null, tween = null, shift = 0, shiftT = 0, focus = 0, CX = 0, CY = 0;
const wide = () => innerWidth > 900;
function driveCard(now) {
  const el = $("insp"), target = insp && now - insp.t0 > 380 ? 1 : 0;
  cardK += (target - cardK) * .13; if (Math.abs(target - cardK) < .002) cardK = target;
  const e = ease(cardK);
  el.style.opacity = e; el.style.visibility = cardK > 0 ? "visible" : "hidden"; el.style.pointerEvents = cardK > .5 ? "auto" : "none";
  el.style.transform = wide() ? `translate(${(1 - e) * 40}px,-50%)` : `translateY(${(1 - e) * 40}px)`;
  if (insp) [...$("insp-body").children].forEach((c, i) => {
    const q = ease(clamp01((now - insp.t0 - 450 - i * 55) / 420));
    c.style.opacity = q; c.style.transform = `translateY(${(1 - q) * 10}px)`;
  });
}
function camTo(rt, zt, dur) {
  const turn = (((rt[0] - rot[0]) % 360) + 540) % 360 - 180;
  tween = {t0: performance.now(), dur: STILL ? 1 : dur, a: [rot[0], rot[1]], d: [turn, rt[1] - rot[1]], z0: zoom, z1: zt};
}
// brackets close in on the inspected store, then a leader line runs out to the card
function drawReticle(st, now) {
  const k = clamp01((now - st.t0 - 500) / 600), x = st._x, y = st._y, s = 46 - 30 * ease(k), l = 8;
  ctx.globalAlpha = k; ctx.strokeStyle = "#fff"; ctx.lineWidth = 2; ctx.lineCap = "square"; ctx.beginPath();
  for (const [sx, sy] of [[-1, -1], [1, -1], [1, 1], [-1, 1]]) {
    ctx.moveTo(x + sx * s, y + sy * (s - l)); ctx.lineTo(x + sx * s, y + sy * s); ctx.lineTo(x + sx * (s - l), y + sy * s);
  }
  ctx.stroke();
  const c = $("insp").getBoundingClientRect(), k2 = ease(clamp01((now - st.t0 - 850) / 450));
  if (wide() && k2 > 0) {
    const tx = c.left - 10, ty = c.top + 44, ex = x + s + 6;
    ctx.globalAlpha = .6; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(ex, y); ctx.lineTo(ex + (tx - ex) * k2, y + (ty - y) * k2); ctx.stroke();
  }
  ctx.globalAlpha = 1; ctx.lineCap = "round";
}
function inspect(st) {
  insp = st; st.t0 = performance.now(); vel = [0, 0]; shiftT = wide() ? 1 : 0; tip.style.display = "none";
  camTo([-st.lon, -st.lat + (wide() ? 0 : 12)], 2.6, 1000); renderInspect(st); showChevron();
}
// closes the card and leaves the camera where it is; uninspect also flies back out to the whole globe
function closeCard() {
  if (!insp) return;
  insp = tween = null; shiftT = 0; idleAt = performance.now() + 2500; showChevron();
}
function uninspect() {
  if (!insp) return;
  closeCard(); camTo([rot[0], -20], 1, 850);
}
function salesHtml(s, latest) {
  const bar = ([k, v]) => `<div class="bar"><span>${esc(k)}</span><i><u style="width:${(v / s.categories[0][1] * 100).toFixed(1)}%"></u></i><span>${money(v)}</span></div>`;
  const sale = r => `<tr><td>${esc(r.id)}</td><td>${esc(r.ts.slice(5, 10))}</td><td>${esc(r.product)}</td><td>×${esc(r.qty)}</td><td>€${esc(r.amount)}</td></tr>`;
  return `<h4>Best seller</h4><p>${esc(s.best[0])} <span class="dim">· ${count(s.best[1])} units</span></p>
    <h4>Revenue by category</h4><div>${s.categories.slice(0, 4).map(bar).join("")}</div>
    <h4>Latest rows</h4><table><tbody>${latest.slice(-5).reverse().map(sale).join("")}</tbody></table>`;
}
function rejectsHtml(reasons, row) {
  return `<h4>Why rows were rejected</h4><p class="rej">${reasons.map(([k, n]) => `${esc(k)} <span class="dim">×${n}</span>`).join(" · ")}
    <br><span class="dim">Last one:</span> <code>${orNull(row.id)}</code> ${esc(REASONS[row.reason][0])}</p>`;
}
function renderInspect(st) {
  const s = {orders: 0, revenue: 0, rejected: 0, ...st.now}, stat = (label, value) => `<div><small>${label}</small><strong>${value}</strong></div>`;
  const deg = (v, pos, neg) => `${Math.abs(v).toFixed(2)}° ${v < 0 ? neg : pos}`;
  let h = `<h3>${esc(st.name)}</h3><p class="where">${esc(st.region)} · ${deg(st.lat, "N", "S")}, ${deg(st.lon, "E", "W")}</p>
    <div class="stats">${stat("Sales", count(s.orders))}${stat("Revenue", money(s.revenue))}
    ${stat("Avg basket", s.orders ? "€" + s.basket.toFixed(2) : "–")}${stat("Rejected rows", count(s.rejected))}</div>`;
  if (!st.now) h += `<p class="dim">${st.got ? "Totals appear when the week's last row for this store lands." : "No rows have reached this store yet. Press + or play to replay a week."}</p>`;
  if (s.orders) h += salesHtml(s, st.latest);
  if (s.reasons) h += rejectsHtml(s.reasons, st.lastReject);
  $("insp-body").innerHTML = h;
}

// ---------- frame loop ----------
function stepTween(now) {
  const k = Math.min(1, (now - tween.t0) / tween.dur), e = k < .5 ? 4 * k * k * k : 1 - Math.pow(-2 * k + 2, 3) / 2;
  rot = [tween.a[0] + tween.d[0] * e, tween.a[1] + tween.d[1] * e, 0];
  if (tween.z1) zoom = zoomT = tween.z0 + (tween.z1 - tween.z0) * e;
  if (k >= 1) tween = null;
}
function spin(now) {
  rot[0] += vel[0]; rot[1] = Math.max(-70, Math.min(70, rot[1] + vel[1])); vel[0] *= .95; vel[1] *= .9;
  if (!STILL && now > idleAt && Math.abs(vel[0]) < .05) rot[0] += .06 / zoom;
}
function moveCamera(now) {
  if (tween) stepTween(now);
  else if (!dragging && !insp) spin(now);
  zoom += (zoomT - zoom) * .2; shift += (shiftT - shift) * .07; focus += ((insp ? 1 : 0) - focus) * .08;
  CX = W / 2 - shift * W * .16; CY = (H - 130) / 2;
  const intro = STILL ? 1 : ease(clamp01((now - t0) / 1800));
  const R = Math.min(W * .46, (H - 210) / 2) * zoom * (.55 + .45 * intro) * (1 - .18 * scrollP);
  proj.translate([CX, CY]).scale(R).rotate(rot); lifted.translate([CX, CY]).rotate(rot);
  return R;
}
function drawGlobe(R) {
  ctx.clearRect(0, 0, W, H); cv.style.opacity = 1 - .82 * scrollP;
  ctx.beginPath(); ctx.arc(CX, CY, R, 0, 7); ctx.fillStyle = "#121212"; ctx.fill();
  ctx.globalAlpha = 1 - .5 * focus; ctx.fillStyle = "rgba(255,255,255,.58)";
  const s = Math.max(1.6, R / 190), centre = [-rot[0], -rot[1]];
  for (const d of DOTS) {
    if (d3.geoDistance(d, centre) > Math.PI / 2 - .02) continue;
    const p = proj(d); ctx.fillRect(p[0] - s / 2, p[1] - s / 2, s, s);
  }
  ctx.globalAlpha = 1; ctx.beginPath(); ctx.arc(CX, CY, R, 0, 7); ctx.strokeStyle = "#2a2a2a"; ctx.lineWidth = 1.5; ctx.stroke();
}
// a spike is the store lifted off the sphere along its normal
function drawStores(R, now) {
  const shown = [];
  for (const st of STORES) {
    st.h += (spikeHeight(st) - st.h) * .08; st.seen = visible(st);
    if (!st.seen) continue;
    const [x, y] = proj([st.lon, st.lat]); st._x = x; st._y = y; shown.push(st);
    ctx.globalAlpha = insp && st !== insp ? 1 - .7 * focus : 1;
    if (st.h > .005) {
      const [tx, ty] = lifted.scale(R * (1 + st.h))([st.lon, st.lat]);
      ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(tx, ty); ctx.strokeStyle = "#fff"; ctx.lineCap = "round"; ctx.lineWidth = 4; ctx.stroke();
      ctx.beginPath(); ctx.arc(tx, ty, 3.5, 0, 7); ctx.fillStyle = "#fff"; ctx.fill();
    }
    const r = 3.6 * (1 + Math.sin(clamp01((now - st.pop) / 450) * Math.PI) * .9);
    ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = "#fff"; ctx.fill(); ctx.lineWidth = 1.5; ctx.strokeStyle = BG; ctx.stroke();
  }
  ctx.globalAlpha = 1;
  return shown;
}
// the arc from the button to the store, at k in 0..1
function arcPoint(f, k, R) {
  const to = f.st?.seen ? [f.st._x, f.st._y] : [CX, CY - R * .2];
  const e = ease(k), mx = (f.from[0] + to[0]) / 2, my = Math.min(f.from[1], to[1]) - H * .25;
  return [(1 - e) * (1 - e) * f.from[0] + 2 * (1 - e) * e * mx + e * e * to[0], (1 - e) * (1 - e) * f.from[1] + 2 * (1 - e) * e * my + e * e * to[1]];
}
function dot([x, y], r, colour, alpha) { ctx.globalAlpha = alpha; ctx.beginPath(); ctx.arc(x, y, r, 0, 7); ctx.fillStyle = colour; ctx.fill(); }
const DROP_AT = .62;
function drawReject(f, k, R) {
  if (k <= DROP_AT || !f.at) { f.at = arcPoint(f, Math.min(k, DROP_AT), R); dot(f.at, 3.4, BAD, 1); return; }
  const t = k - DROP_AT;
  dot([f.at[0] + t * 60, f.at[1] + t * t * H * 1.1], 3.4, BAD, Math.max(0, 1 - t * 1.1));
}
// draws one row in flight and says whether it is still in the air
function stepFlight(f, R) {
  if (!f.dur && replayNow < f.t0) return true;
  if (f.dur) f.age += flightStep; else takeOff(f);
  const k = f.age / f.dur, [lands, ends] = f.row.reason ? [.55, 1.9] : [1, 1];
  if (!f.counted && k >= lands) { f.counted = true; land(f); }
  if (k >= ends) return false;
  if (f.row.reason) drawReject(f, k, R); else dot(arcPoint(f, k, R), 2.6, "#fff", 1);
  return true;
}
// kept rows arc onto the store; rejected rows are red and fall away before they reach it
function drawFlights(R) {
  for (let i = flights.length - 1; i >= 0; i--) if (!stepFlight(flights[i], R)) flights.splice(i, 1);
  ctx.globalAlpha = 1;
}
const overlaps = (a, b) => a[0] < b[0] + b[2] && b[0] < a[0] + a[2] && a[1] < b[1] + b[3] && b[1] < a[1] + a[3];
function labelRank(st) { return st === insp ? 2 : st === hoverSt ? 1 : 0; }
function drawLabels(shown, now) {
  ctx.font = "600 12px system-ui,sans-serif"; ctx.textBaseline = "middle"; ctx.lineJoin = "round";
  const boxes = [], revenue = st => st.now?.revenue || 0;
  for (const st of shown.sort((a, b) => labelRank(b) - labelRank(a) || revenue(b) - revenue(a))) {
    const box = [st._x + 6, st._y - 9, ctx.measureText(st.name).width + 12, 18];
    if ((!labelRank(st) && now - st.hot > 2500) || boxes.some(b => overlaps(b, box))) continue;
    boxes.push(box); ctx.lineWidth = 4; ctx.strokeStyle = BG; ctx.strokeText(st.name, st._x + 9, st._y);
    ctx.fillStyle = "#f2f2f2"; ctx.fillText(st.name, st._x + 9, st._y);
  }
}
function frame() {
  const now = performance.now(), R = moveCamera(now);
  tick(now);
  drawGlobe(R);
  const shown = drawStores(R, now);
  if (insp?.seen) drawReticle(insp, now);
  drawFlights(R); drawLabels(shown, now); driveCard(now); renderClock();
  wakeWaiters();
  if (dirty) { dirty = false; renderDash(); }
  requestAnimationFrame(frame);
}

// ---------- pointer ----------
function nearest(e, reach) {
  let hit = null, best = reach;
  for (const st of STORES) {
    if (!st.seen) continue;
    const d = Math.hypot(st._x - e.clientX, st._y - e.clientY);
    if (d < best) { best = d; hit = st; }
  }
  return hit;
}
const isClick = e => Math.hypot(e.clientX - downAt[0], e.clientY - downAt[1]) < 5;
const pointers = new Map();   // the fingers or buttons that are down
let pinch = null;             // the finger distance and the zoom when the second finger came down
const spread = () => { const [a, b] = [...pointers.values()]; return Math.hypot(a[0] - b[0], a[1] - b[1]) || 1; };
function zoomTo(z) {
  if (z < zoomT) closeCard();
  if (tween) tween.z1 = 0;   // keep turning to the store, but the hand decides the zoom
  zoomT = Math.max(.7, Math.min(4, z)); idleAt = performance.now() + 3000;
}
// a mouse notch is about 100 px; a trackpad pinch arrives as ctrl+wheel with much smaller steps
function wheelPixels(e) {
  const px = e.deltaY * (e.deltaMode ? 33 : 1) * (e.ctrlKey ? 8 : 1);
  return Math.max(-120, Math.min(120, px));
}
function drag(e) {
  if (last === downAt && isClick(e)) return;
  const k = .3 / zoom, dx = (e.clientX - last[0]) * k, dy = (e.clientY - last[1]) * k;
  last = [e.clientX, e.clientY]; closeCard(); tween = null;
  rot[0] += dx; rot[1] = Math.max(-70, Math.min(70, rot[1] - dy)); vel = [dx * .7, -dy * .7];
}
function showTip(st, e) {
  const {orders, revenue} = {orders: 0, revenue: 0, ...st.now};
  tip.style.display = "block"; tip.style.left = Math.min(e.clientX + 14, innerWidth - 190) + "px"; tip.style.top = e.clientY + 12 + "px";
  tip.innerHTML = `<b>${esc(st.name)}</b>, ${esc(st.region)}<br>${count(orders)} sales, ${money(revenue)}`;
}
function hover(e) {
  hoverSt = nearest(e, 14); cv.style.cursor = hoverSt ? "pointer" : "";
  if (hoverSt && !insp) showTip(hoverSt, e); else tip.style.display = "none";
}
function endDrag(e) {
  pointers.delete(e.pointerId); pinch = null; dragging = false; idleAt = performance.now() + 3000; cv.classList.remove("grab");
}
cv.addEventListener("pointerdown", e => {
  pointers.set(e.pointerId, [e.clientX, e.clientY]);
  if (pointers.size > 1) { dragging = false; pinch = {spread: spread(), zoom: zoomT}; return; }
  dragging = true; downAt = last = [e.clientX, e.clientY]; vel = [0, 0]; cv.setPointerCapture(e.pointerId); cv.classList.add("grab");
});
cv.addEventListener("pointermove", e => {
  if (pointers.has(e.pointerId)) pointers.set(e.pointerId, [e.clientX, e.clientY]);
  if (pinch) zoomTo(pinch.zoom * spread() / pinch.spread);
  else if (dragging) drag(e);
  else if (!pointers.size) hover(e);
});
cv.addEventListener("pointerup", e => {
  if (dragging && isClick(e)) {
    const hit = nearest(e, e.pointerType === "touch" ? 26 : 16);
    if (!hit) uninspect(); else if (hit !== insp) inspect(hit);
  }
  endDrag(e);
});
cv.addEventListener("pointercancel", endDrag);   // the browser took a vertical swipe over for scrolling
cv.addEventListener("pointerleave", () => { hoverSt = null; tip.style.display = "none"; });
cv.addEventListener("wheel", e => {
  const now = performance.now();
  if (scrollY >= 1) return;
  if (now - pagedAt < 200) { pagedAt = now; return; }   // still the gesture that scrolled the page back up here
  e.preventDefault(); zoomTo(zoomT * Math.exp(-wheelPixels(e) * .002));
}, {passive: false});
// touch-action still allows a vertical pan, which two spreading fingers would start
for (const type of ["touchstart", "touchmove"]) cv.addEventListener(type, e => { if (e.touches.length > 1 && e.cancelable) e.preventDefault(); }, {passive: false});

$("go").onclick = () => replay("step"); $("play").onclick = togglePlay; $("restart").onclick = restart; $("inspx").onclick = uninspect;
$("chev").onclick = () => { scrollTo({top: innerHeight * .92}); $("details").focus({preventScroll: true}); };   // the arrow hides, so focus moves on
$("speeds").onchange = e => { speed = Number(e.target.value); };
function onKey(e) {
  if (e.key === "Escape") uninspect();
  if (e.key !== " " || e.repeat || e.target.closest?.("button, a, input:not(:checked)")) return;
  e.preventDefault(); togglePlay();
}
addEventListener("keydown", onKey);

// cards slide in as they scroll into view
const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) e.target.classList.add("in"); }), {threshold: .1});
document.querySelectorAll(".card").forEach(c => io.observe(c));

async function start() {
  const [topo, index] = await Promise.all([getJson("land.json"), getJson("data/index.json")]);
  STORES = index.stores.map(s => ({...s, ...BLANK_STORE, latest: []}));
  byName = Object.fromEntries(STORES.map(s => [s.name, s])); FILES = index.batches; maxRevenue = index.top_revenue;
  renderLineage(index.tables); fillDots(topojson.feature(topo, topo.objects.land)); setPhase("idle");
}
fit(); onScroll(); requestAnimationFrame(frame);   // a reload can restore a scrolled position
start().catch(e => { $("tablemeta").textContent = `could not load the data (${e.message})`; });
