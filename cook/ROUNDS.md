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
