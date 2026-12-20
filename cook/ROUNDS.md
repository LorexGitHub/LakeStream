# Rounds

Start: 2026-12-20T07:14:15+01:00

## Decisions
- "keep 1 flat" read as: one of three styles must be flat; others free (dots, blueprint).
- Generate reveals the dashboard by smooth-scrolling after the batch lands.

## Round 1 (07:23)
Focus: user feedback. Make it original, globe-only hero, fade on scroll, 3 styles with one flat, more animation.
Changed: full-viewport fixed canvas; hero has no text; globe fades to 18% and shrinks on scroll; styles flat/dots/blueprint (?style=, swatches); intro spin-in; rows fly from the button and arc onto stores; drops fall off; revenue spikes; counters ease; cards slide in; label collision; Generate auto-reveals the dashboard once.
Fixed: double zoom made the globe small; miter spikes on label halos; wheel no longer blocks page scroll (ctrl+wheel zooms).
Measured: no console errors in headless Chromium for all 3 styles.
Critic scores: not run (30 min cap). Motion: not measured, stills only.
Known gaps: dot style is coarse; blueprint cards read washed out over the globe; mobile layout not checked.

## Round 2 (07:36)
User feedback: "i like 2. but the pallet looks ai generated to me. maybe use white instead of this teal. also i want a button to regenerate the dataset and want to be able to adjust it"
Changed: kept only the dot style; monochrome palette (white on near-black, red only for drops); removed flat and blueprint; added a controls panel (rows per batch, defect rate, duplicate rate, defect types) and a regenerate button that resets stats and runs a fresh batch.
Measured: headless Chromium run of generate, change rows to 120, regenerate, open controls; no console errors.
Critic scores: not run. Motion: not measured.

## Round 3 (07:53)
User feedback: "i want to be able to click on a point. then it should show me its data ... a cool inspect/zoom animation for a single point would be nice." and the arrow is "a little too close to the globe or to big or the globe is too low."
Changed: click a store to inspect: camera flies and zooms to it, globe shifts left, land and other stores dim, brackets close in, leader line runs to a card with sales, revenue, avg basket, rejected rows, best seller, category bars, latest rows, and the last rejected row with its reason. Card updates live while rows land. Esc, x, clicking empty globe or dragging closes it. Globe now sits higher ((H-130)/2, radius (H-210)/2); chevron 22px.
Measured: headless run with a synthetic click on the top store: card visible with data, no console errors. Card entrance moved from CSS transitions to the frame loop (CSS transition stayed at opacity 0 under headless virtual time).
Critic scores: not run. Motion: not measured.

## Verdict (2026-12-20)
User: "i like this very much". Approved: monochrome dot globe, globe-only hero that fades on scroll, data controls, regenerate, click-to-inspect.
Question settled: the showcase is a globe-first static page fed by gold tables; the dashboard sits below the fold.
Not yet decided: whether the real page writes to Databricks or replays snapshot batches.
