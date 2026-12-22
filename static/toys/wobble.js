/* Cycloidal drive you wind with a finger. The disc outline is the real curve (a shortened epitrochoid
   offset by the pin radius), so the lobes genuinely roll around the pins. params: {ratio} */
WireToy("wobble", (el, params, kit) => {
  const TAU = Math.PI * 2, teal = kit.css("--dad"), pink = kit.css("--nick"), yellow = kit.css("--yellow");
  let n = params.ratio || 10;      // lobes = reduction ratio; pins = n + 1
  let phi = 0, start = 0;          // crank angle
  let spin = 0, drag = null, R = 100, E = 5, pr = 7, path, cx = 0, cy = 0, moved = false, won = false;
  const { cv, g, onResize } = kit.canvas(w => Math.min(w * .92, 420), "A wobbling disc rolling inside a ring of pins. Drag to wind the yellow crank.");
  cv.style.touchAction = "pan-y"; cv.tabIndex = 0;

  function shape() {
    const { w, h } = kit.size(); cx = w / 2; cy = h / 2; R = Math.min(w, h) / 2 - 24;
    const N = n + 1; pr = Math.min(11, R * Math.PI / N * .5); E = R / N * .62;
    path = new Path2D();
    const steps = Math.max(360, N * 26);
    for (let i = 0; i <= steps; i++) {
      const t = i / steps * TAU, k = R / (E * N);
      const psi = Math.atan2(Math.sin(n * t), k - Math.cos(n * t));   // which way "out" is, so we can step in by a pin radius
      const x = R * Math.cos(t) - pr * Math.cos(t - psi) - E * Math.cos(N * t);
      const y = R * Math.sin(t) - pr * Math.sin(t - psi) - E * Math.sin(N * t);
      i ? path.lineTo(x, y) : path.moveTo(x, y);
    }
    path.closePath(); draw();
  }

  const inR = kit.readout("CRANK TURNS", "yellow"), outR = kit.readout("DISC TURNED", "pink"), force = kit.readout("PUSH", "teal");
  kit.slider("Bumps on the disc", 5, 32, n, v => { n = v; phi = start = 0; won = false; force(`×${n}`); shape(); hint(); return v; });
  const motor = kit.button(spin ? "Stop" : "Motor on", b => { spin = spin ? 0 : 1; b.textContent = spin ? "Motor off" : "Motor on"; b.classList.toggle("on", !!spin); moved = true; });
  kit.button("Reset", () => { phi = start = 0; won = false; spin = 0; motor.textContent = "Motor on"; motor.classList.remove("on"); draw(); hint(); });

  function hint() {
    const turns = Math.abs(phi) / TAU;
    if (!moved) return kit.say("Put a finger on it and wind the yellow crank once around. Watch the pink bump.");
    if (won) return kit.say(`Half a turn of the disc cost ${(n / 2).toFixed(n % 2 ? 1 : 0)} turns of the crank. That's ${n}:1 from one part.${n === 32 ? " Same as the real one." : " The real one is 32. Slide it up and try."}`);
    if (turns < .95) return kit.say("Keep going. All the way around…");
    if (turns < 2.2) return kit.say("One full turn, and the pink bump only slid back one gap. Backwards, too.");
    kit.say(`You trade ${n}× the winding for about ${n}× the push. Now get the pink bump to the far side.`);
  }

  function draw() {
    const { w, h } = kit.size(), rot = -phi / n, dx = E * Math.cos(phi), dy = E * Math.sin(phi), N = n + 1;
    g.clearRect(0, 0, w, h); g.save(); g.translate(cx, cy);
    g.beginPath(); g.arc(0, 0, R + pr + 7, 0, TAU); g.lineWidth = 3; g.strokeStyle = "#3a3a4c"; g.stroke();
    // disc
    g.save(); g.translate(dx, dy); g.rotate(rot);
    g.fillStyle = teal; g.globalAlpha = .2; g.fill(path); g.globalAlpha = 1; g.lineWidth = 3; g.strokeStyle = teal; g.stroke(path);
    const r0 = R - pr - E, a = Math.PI / n;              // a lobe tip sits half a lobe from t = 0
    g.fillStyle = pink; g.beginPath(); g.moveTo(r0 * .72 * Math.cos(a), r0 * .72 * Math.sin(a));
    g.arc(0, 0, r0 + E * 1.7, a - Math.PI / n * .55, a + Math.PI / n * .55); g.closePath(); g.fill();
    for (let i = 0; i < 6; i++) { g.beginPath(); g.arc(R * .52 * Math.cos(i * TAU / 6), R * .52 * Math.sin(i * TAU / 6), R * .07 + E, 0, TAU); g.fillStyle = "#0b0b10"; g.fill(); g.lineWidth = 2; g.strokeStyle = teal; g.stroke(); }
    g.restore();
    // pins
    for (let i = 0; i < N; i++) { const t = i * TAU / N; g.beginPath(); g.arc(R * Math.cos(t), R * Math.sin(t), pr, 0, TAU); g.fillStyle = "#f3f1ea"; g.fill(); }
    // output arm: pinned through the holes, so it turns with the disc but not the wobble
    g.save(); g.rotate(rot + Math.PI / n);
    for (let i = 0; i < 6; i++) { g.beginPath(); g.arc(R * .52 * Math.cos(i * TAU / 6 - Math.PI / n), R * .52 * Math.sin(i * TAU / 6 - Math.PI / n), R * .07, 0, TAU); g.fillStyle = pink; g.globalAlpha = .55; g.fill(); g.globalAlpha = 1; }
    g.restore();
    // crank
    g.beginPath(); g.arc(dx, dy, R * .2, 0, TAU); g.fillStyle = "#0b0b10"; g.fill(); g.lineWidth = 3; g.strokeStyle = yellow; g.stroke();
    g.lineCap = "round"; g.lineWidth = 9; g.beginPath(); g.moveTo(0, 0); g.lineTo(R * .36 * Math.cos(phi), R * .36 * Math.sin(phi)); g.stroke();
    g.beginPath(); g.arc(R * .36 * Math.cos(phi), R * .36 * Math.sin(phi), 13, 0, TAU); g.fillStyle = yellow; g.fill();
    if (!moved) { g.lineWidth = 3; g.setLineDash([5, 8]); g.beginPath(); g.arc(0, 0, R * .36, .5, 5.4); g.stroke(); g.setLineDash([]); }
    g.restore();
    inR((Math.abs(phi) / TAU).toFixed(1)); outR(`${Math.round(Math.abs(rot) * 180 / Math.PI)}°`);
  }

  function turn(d) {
    const before = Math.abs(phi / n); phi += d; moved = true;
    if (!won && before < Math.PI && Math.abs(phi / n) >= Math.PI) { won = true; }
    draw(); hint();
  }
  const angle = e => { const b = cv.getBoundingClientRect(); return Math.atan2(e.clientY - b.top - cy, e.clientX - b.left - cx); };
  cv.addEventListener("pointerdown", e => {
    const b = cv.getBoundingClientRect(); if (Math.hypot(e.clientX - b.left - cx, e.clientY - b.top - cy) > R * .85) return;   // the rim still scrolls the page
    drag = angle(e); cv.setPointerCapture(e.pointerId); });
  cv.addEventListener("pointermove", e => { if (drag === null) return; const a = angle(e); let d = a - drag; d = Math.atan2(Math.sin(d), Math.cos(d)); drag = a; turn(d); });
  ["pointerup", "pointercancel"].forEach(t => cv.addEventListener(t, () => { drag = null; }));
  // iOS scrolls on a mostly-vertical drag unless we claim it once the finger is on the mechanism
  cv.addEventListener("touchmove", e => { if (drag !== null) e.preventDefault(); }, { passive: false });
  cv.addEventListener("keydown", e => { const k = { ArrowRight: .35, ArrowLeft: -.35 }[e.key]; if (k) { e.preventDefault(); turn(k); } });
  onResize(shape); shape(); hint();
  return { step(dt) { if (spin && drag === null) turn(dt * 7); } };
});
