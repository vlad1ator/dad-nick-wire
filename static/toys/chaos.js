/* Two double pendulums released almost together. params: {gap} in degrees. Teal and pink agree, then don't. */
WireToy("chaos", (el, params, kit) => {
  const TAU = Math.PI * 2, col = [kit.css("--dad"), kit.css("--nick")];
  let gap = params.gap ?? .1, P, trail, time, split, held = false, run = !kit.calm;
  const { cv, g, onResize } = kit.canvas(w => Math.min(w * .95, 420), "Two double pendulums, released from almost the same angle. Drag to lift them.");
  cv.style.touchAction = "none";
  const T = kit.readout("SECONDS", "yellow"), D = kit.readout("SPLIT AFTER", "pink");
  const drop = a => { P = [a, a + gap * Math.PI / 180].map(x => [x, x + .4, 0, 0]); trail = [[], []]; time = 0; split = null; D("…"); kit.say("Teal and pink started almost together. Watch for the moment they stop agreeing."); };
  kit.slider("Difference at the start", 1, 50, gap * 10, v => { gap = v / 10; if (P) { drop(P[0][0]); draw(); } return `${gap.toFixed(1)}°`; });
  const btn = kit.button(run ? "Pause" : "Let go", () => { run = !run; btn.textContent = run ? "Pause" : "Let go"; });
  kit.button("Again", () => { drop(2.1); run = true; btn.textContent = "Pause"; });
  const f = ([a, b, u, v]) => { const d = a - b, m = 3 - Math.cos(2 * d), G = 9.8;
    return [u, v, (-3 * G * Math.sin(a) - G * Math.sin(a - 2 * b) - 2 * Math.sin(d) * (v * v + u * u * Math.cos(d))) / m, 2 * Math.sin(d) * (2 * u * u + 2 * G * Math.cos(a) + v * v * Math.cos(d)) / m]; };
  const mix = (s, k, h) => s.map((x, i) => x + k[i] * h);
  const rk = (s, h) => { const a = f(s), b = f(mix(s, a, h / 2)), c = f(mix(s, b, h / 2)), d = f(mix(s, c, h)); return s.map((x, i) => x + h / 6 * (a[i] + 2 * b[i] + 2 * c[i] + d[i])); };
  const tip = s => { const { w, h } = kit.size(), L = Math.min(w, h) * .225, x = w / 2 + L * Math.sin(s[0]), y = h * .46 + L * Math.cos(s[0]); return [x, y, x + L * Math.sin(s[1]), y + L * Math.cos(s[1]), L]; };
  function draw() {
    const { w, h } = kit.size(); g.clearRect(0, 0, w, h); g.lineCap = "round";
    P.forEach((s, i) => { g.strokeStyle = col[i]; g.lineWidth = 2; g.globalAlpha = .45; g.beginPath(); trail[i].forEach(([x, y], k) => k ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke(); g.globalAlpha = 1;
      const [x, y, X, Y] = tip(s); g.lineWidth = 5; g.beginPath(); g.moveTo(w / 2, h * .46); g.lineTo(x, y); g.lineTo(X, Y); g.stroke(); g.fillStyle = col[i]; g.beginPath(); g.arc(X, Y, 10, 0, TAU); g.fill(); });
    T(time.toFixed(1));
  }
  const move = e => { const b = cv.getBoundingClientRect(), { w, h } = kit.size(); drop(Math.atan2(e.clientX - b.left - w / 2, e.clientY - b.top - h * .46)); draw(); };
  cv.addEventListener("pointerdown", e => { held = true; cv.setPointerCapture(e.pointerId); move(e); });
  cv.addEventListener("pointermove", e => held && move(e)); ["pointerup", "pointercancel"].forEach(t => cv.addEventListener(t, () => { if (held) { held = false; run = true; btn.textContent = "Pause"; } }));
  onResize(() => { trail = [[], []]; draw(); }); drop(2.1); draw();
  return { step(dt) {
    if (held || !run) return;
    for (let k = 0; k < 8; k++) P = P.map(s => rk(s, dt / 8)); time += dt;
    const a = tip(P[0]), b = tip(P[1]); P.forEach((s, i) => { const t = tip(s); trail[i].push([t[2], t[3]]); if (trail[i].length > 90) trail[i].shift(); });
    if (split === null && Math.hypot(a[2] - b[2], a[3] - b[3]) > a[4] * .6) { split = time; D(`${time.toFixed(1)}s`); kit.say(`${gap.toFixed(1)}° apart was enough. Make the difference ten times smaller and you only buy a couple more seconds.`); }
    draw();
  } };
});
