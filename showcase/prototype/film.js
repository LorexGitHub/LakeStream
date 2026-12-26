// PROTOTYPE, throwaway. Films the real page, showcase/site, frame by frame on a virtual clock.
// Nothing in the page is changed or faked: real clicks, real exported rows. Only captions and a pointer are drawn on top.
//
// Run: npm i playwright-core (outside the repo), start `python -m http.server 8123 -d showcase/site`, then
//   NODE_PATH=<node_modules> FFMPEG=<ffmpeg> node showcase/prototype/film.js <tour|loop|reject> <out.mp4> [fps]
const {chromium} = require("playwright-core"), {spawn} = require("child_process"), fs = require("fs"), path = require("path");
const [,, cut, out, fpsArg] = process.argv, FPS = Number(fpsArg || 60), SKIP = 60 / FPS, DT = 1000 / 60;
const LOGO = fs.readFileSync(path.join(__dirname, "marks", (process.env.LOGO || "a") + "-dark.svg"), "utf8").replaceAll('"t"', '"end"').replaceAll("#t)", "#end)");

function shim() {
  let now = 0, id = 0, queue = new Map(), seed = 7;
  performance.now = () => now;
  window.requestAnimationFrame = f => (queue.set(++id, f), id);
  Math.random = () => (seed = seed * 16807 % 2147483647) / 2147483647;
  const seen = new WeakSet();
  window.__step = dt => {
    now += dt;
    const due = [...queue.values()]; queue = new Map(); due.forEach(f => f(now));
    for (const a of document.getAnimations()) {      // CSS transitions follow the same clock
      if (!seen.has(a)) { seen.add(a); a.pause(); a.currentTime = 0; continue; }
      const t = a.currentTime + dt;
      if (t >= a.effect.getComputedTiming().endTime) a.finish(); else a.currentTime = t;
    }
  };
}
const overlay = logo => {
  const root = document.createElement("div");
  root.innerHTML = `<style>
   #f-cap{position:fixed;z-index:50;left:40px;top:84px;max-width:400px;font:650 25px/1.25 system-ui;letter-spacing:-.015em;color:#f2f2f2;text-shadow:0 0 12px #0a0a0a,0 0 4px #0a0a0a;pointer-events:none}
   #f-cur{position:fixed;z-index:60;left:0;top:0;width:26px;height:26px;pointer-events:none;opacity:0}
   #f-ring{position:fixed;z-index:59;width:44px;height:44px;margin:-22px;border-radius:50%;border:2px solid #fff;opacity:0;pointer-events:none}
   #f-end{position:fixed;inset:0;z-index:70;background:#0a0a0a;display:grid;place-content:center;justify-items:center;gap:26px;opacity:0;pointer-events:none;font:500 19px system-ui;color:#949494}
   #f-end svg{height:150px;width:auto}</style>
   <div id="f-cap"></div><div id="f-ring"></div>
   <svg id="f-cur" viewBox="0 0 24 24"><path d="M4 2l15 11-7 1-4 7z" fill="#fff" stroke="#0a0a0a" stroke-width="1.5" stroke-linejoin="round"/></svg>
   <div id="f-end">${logo}<div>lorexgithub.github.io/StoreAtlas</div></div>`;
  document.body.append(root);
};

(async () => {
  const browser = await chromium.launch({args: ["--force-color-profile=srgb"]});
  const page = await browser.newPage({viewport: {width: 1280, height: 720}, deviceScaleFactor: 1.5, colorScheme: "dark"});
  page.on("pageerror", e => { console.error("PAGE ERROR", e.message); process.exitCode = 1; });
  await page.addInitScript(shim);
  await page.goto(process.env.URL || "http://localhost:8123", {waitUntil: "networkidle"});
  await page.evaluate(overlay, LOGO);
  const cdp = await page.context().newCDPSession(page);
  const ff = spawn(process.env.FFMPEG, ["-y", "-loglevel", "error", "-f", "image2pipe", "-c:v", "mjpeg", "-r", String(FPS), "-i", "-",
    "-vf", "scale=1920:1080:in_range=pc:out_range=tv:out_color_matrix=bt709,format=yuv420p", "-color_range", "tv", "-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709",
    "-c:v", "libx264", "-preset", "slow", "-crf", "23","-movflags", "+faststart", out], {stdio: ["pipe", "inherit", "inherit"]});
  let n = 0, cur = [900, 760], cap = {text: "", a: 0}, ring = 9, end = 0, endT = 0, showCur = 0, showCurT = 0, scroll = null;
  async function frame() {
    if (cap.next !== undefined) { cap.a -= .1; if (cap.a <= 0) { cap.text = cap.next; delete cap.next; } } else if (cap.a < 1) cap.a = Math.min(1, cap.a + .07);
    ring += 1 / 26; end += (endT - end) * .12; showCur += (showCurT - showCur) * .15;
    if (scroll) { scroll.k = Math.min(1, scroll.k + DT / scroll.ms); }
    const o = {cap: cap.text, a: Math.max(0, cap.a), cur, ring, end, showCur, scroll: scroll && scroll.from + (scroll.to - scroll.from) * (scroll.k < .5 ? 2 * scroll.k ** 2 : 1 - (2 - 2 * scroll.k) ** 2 / 2), box: scroll?.box};
    if (scroll?.k >= 1) scroll = null;
    await page.evaluate(([dt, o]) => {
      const $$ = i => document.getElementById(i);
      $$("f-cap").textContent = o.cap; $$("f-cap").style.opacity = o.a;
      $$("f-cap").style.left = 40 + dock * (document.getElementById("data").offsetWidth - 14) + "px";
      $$("f-cap").style.maxWidth = 400 - 235 * dock + "px";  // stay clear of the globe beside the panel
      $$("f-cur").style.transform = `translate(${o.cur[0] - 4}px,${o.cur[1] - 2}px)`; $$("f-cur").style.opacity = o.showCur;
      const r = $$("f-ring").style, q = Math.min(1, o.ring); r.left = o.cur[0] + "px"; r.top = o.cur[1] + "px"; r.opacity = (1 - q) * .9; r.transform = `scale(${.3 + q})`;
      $$("f-end").style.opacity = o.end;
      if (o.scroll !== null) document.querySelector(o.box).scrollTop = o.scroll;
      __step(dt);
    }, [DT, o]);
    if (n++ % SKIP) return;
    const {data} = await cdp.send("Page.captureScreenshot", {format: "jpeg", quality: 95, clip: {x: 0, y: 0, width: 1280, height: 720, scale: 1.5}});
    if (!ff.stdin.write(Buffer.from(data, "base64"))) await new Promise(r => ff.stdin.once("drain", r));
  }
  const run = async s => { for (let i = 0; i < s * 60; i++) await frame(); };
  const say = t => { cap.next = t; };
  const glide = async (x, y, s = .8) => {
    const [x0, y0] = cur; showCurT = 1;
    for (let i = 1; i <= s * 60; i++) { const k = i / (s * 60), e = k < .5 ? 4 * k ** 3 : 1 - (-2 * k + 2) ** 3 / 2; cur = [x0 + (x - x0) * e, y0 + (y - y0) * e]; await page.mouse.move(...cur); await frame(); }
  };
  const press = async () => { ring = 0; await page.mouse.down(); await run(.08); await page.mouse.up(); };
  const click = async (sel, s) => { const b = await page.locator(sel).boundingBox(); await glide(b.x + b.width / 2, b.y + b.height / 2, s); await press(); };
  const park = () => { showCurT = 0; };
  const scrollTo = async (sel, ms, box = "#data") => {
    const [from, to] = await page.evaluate(([s, b]) => { const e = document.querySelector(s), p = document.querySelector(b); return [p.scrollTop, p.scrollTop + e.getBoundingClientRect().top - p.getBoundingClientRect().top - 16]; }, [sel, box]);
    scroll = {from, to, ms, k: 0, box};
  };
  const waitIdle = async (max = 8) => { for (let i = 0; i < max * 60 && await page.evaluate(() => phase !== "idle" || flights.length > 0); i++) await frame(); };
  const store = () => page.evaluate(() => {
    const ok = STORES.filter(s => s.seen && s.now && s.now.reasons && s._y > 130 && s._y < 480 && Math.hypot(s._x - CX, s._y - CY) < 190)
      .filter(s => !STORES.some(o => o !== s && o.seen && Math.hypot(o._x - s._x, o._y - s._y) < 18));
    return ok.sort((a, b) => b.now.revenue - a.now.revenue).map(s => s.name)[0];
  });
  const clickStore = async () => {
    const name = await store(); console.log("store", name);
    const at = () => page.evaluate(n => [byName[n]._x, byName[n]._y], name);
    const p = await at(); await glide(...p, .9); const q = await at(); await glide(...q, .1); await press();
    const got = await page.evaluate(() => insp?.name); if (got !== name) throw new Error(`clicked ${name}, inspected ${got}`);
  };

  const turnToEurope = async () => {
    await glide(560, 330, .7); await page.mouse.down();
    const px = await page.evaluate(() => (((-12 - rot[0]) % 360 + 540) % 360 - 180) / .3);
    await glide(560 + px * .93, 318, 1.3); await page.mouse.up();
  };
  const CUTS = {
    async tour() {
      say("41 stores, one dot each."); await run(2); await turnToEurope(); await run(.5);
      await click("#go", .9); say("Press + to replay a week of rows from Databricks."); await run(.5); park(); await run(2.4);
      say("Red rows failed a check in silver. They never reach a store."); await waitIdle(); await run(.6);
      await click("#toggle", .8); say("Databricks computes every total."); await run(.4); park(); await run(2.6);
      await scrollTo("#data .card:nth-child(2)", 1400); say("The pipeline, and what each layer kept."); await run(4.2);
      await click("#toggle", .8); say("Or play the weeks live."); await run(.8); await click("#play", .8); await run(.7);
      await click("#speeds label:nth-child(4)", .7); say("Each sale leaves at its own timestamp."); await run(.4); park(); await run(9);
      await click("#play", .7); say(""); await run(1.3);
      await clickStore(); await run(.3); park(); await run(.6); say("Click a store to see its sales and its rejects."); await run(4.6);
      say(""); endT = 1; await run(3);
    },
    async loop() {
      await run(1.5); await turnToEurope();
      await click("#play", .7); await click("#speeds label:nth-child(4)", .6); park(); await run(11);
    },
    async reject() {
      await run(1); await turnToEurope(); await click("#toggle", .8); await run(.6); say("What happens to a bad row?");
      await scrollTo("#data .card:nth-child(3)", 900); park(); await run(1.6);
      await click("#go", .8); say("Bronze takes every row, broken ones too."); await run(.3); park(); await run(2);
      say("Silver checks each one and names the reason.");
      for (let i = 1; i <= 45; i++) { await page.evaluate(k => { const t = document.querySelector(".tablewrap"); t.scrollLeft = (t.scrollWidth - t.clientWidth) * k; }, 1 - (1 - i / 45) ** 3); await frame(); }
      await run(3);
      await scrollTo("#data .card:nth-child(1) .rules", 1100); await waitIdle(); say("The rejects are counted by reason."); await run(3.4);
      await scrollTo("#data .card:nth-child(4)", 1400); say("Every one is kept in its own gold table."); await run(4);
      say(""); endT = 1; await run(2.6);
    },
  };
  const t = Date.now(); await CUTS[cut]();
  ff.stdin.end(); await new Promise(r => ff.on("close", r)); await browser.close();
  console.log(cut, (n / 60).toFixed(1) + "s", "rendered in", Math.round((Date.now() - t) / 1000) + "s", (fs.statSync(out).size / 1e6).toFixed(1) + " MB");
})().catch(e => { console.error(e); process.exit(1); });
