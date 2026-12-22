/* BROWNOUT screen: two phones or laptops, one call, no server. Everything crosses the country as a spoken code. */
(function () {
  const B = window.Brownout, $ = (s, r = document) => r.querySelector(s);
  const app = $("#play"), DATE = app.dataset.date, crates = B.lineup(DATE);
  const ICON = { stove: "🍳", eggs: "🥚", rack: "🖥️", piano: "🎹", tank: "🐠", balls: "🎳", mystery: "❓" };
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches, KEY = `brownout-${DATE}`;
  const css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const INK = { dad: css("--dad"), nick: css("--nick") }, NAME = { dad: "Dad", nick: "Nick" };
  const load = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
  const save = () => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch {} };
  const st = Object.assign({ at: 0, best: {}, log: {}, set: {}, duel: {} }, load(KEY, {}));
  let me = load("wire-who", null), playing = null;
  const RUNS = 3, DUEL = 4;

  const other = () => me === "dad" ? "nick" : "dad";
  const roleOf = (who, i) => (who === "dad") === (i < 2) ? "S" : "W";           // crates 1-2 Dad is the shoulder, 3-4 they swap
  const who = (role, i) => roleOf("dad", i) === role ? "dad" : "nick";
  const setOf = (i, role) => (st.set[`${i}${role}`] ||= role === "S" ? [10, 10] : [10, 10]);
  const fmt = t => t.toFixed(2) + "s";
  const el = (tag, cls, text) => { const n = document.createElement(tag); if (cls) n.className = cls; if (text != null) n.textContent = text; return n; };

  // ---------------------------------------------------------------- scene
  const cv = $("#scene"), g = cv.getContext("2d");
  let last = null;                                         // what to repaint if the phone's address bar slides and resizes us
  function draw(x, y, w, h, crate, f, colors, clock) {
    const [a, b, v, i1, i2, dark] = f, s = Math.min(w / 352, h / 230);
    g.save(); g.beginPath(); g.rect(x, y, w, h); g.clip(); g.translate(x + w / 2 + 8 * s, y + h - 22 * s); g.scale(s, s);
    g.globalAlpha = dark ? .22 : 1;
    g.strokeStyle = "#34344a"; g.lineWidth = 2; g.beginPath(); g.moveTo(-200, 0); g.lineTo(200, 0); g.stroke();
    g.fillStyle = "#34344a"; g.fillRect(26, -96, 126, 7); g.fillRect(140, -96, 7, 96);                       // shelf
    g.fillStyle = "#26263a"; g.beginPath(); g.moveTo(-26, 0); g.lineTo(26, 0); g.lineTo(12, -24); g.lineTo(-12, -24); g.fill();
    const L = 96, A = Math.PI - a, ex = Math.cos(A) * L, ey = -20 - Math.sin(A) * L, W = Math.PI - b, r = 50;
    const wx = ex + Math.cos(W) * r, wy = ey - Math.sin(W) * r;
    const link = (x1, y1, x2, y2, c, wd) => { g.lineCap = "round"; g.strokeStyle = c; g.lineWidth = wd; g.beginPath(); g.moveTo(x1, y1); g.lineTo(x2, y2); g.stroke(); };
    link(0, -20, ex, ey, colors[0], 15); link(ex, ey, wx, wy, colors[1], 10);
    for (const [px, py, c, R] of [[0, -20, colors[0], 13], [ex, ey, colors[1], 11]]) { g.fillStyle = "#0b0b10"; g.strokeStyle = c; g.lineWidth = 4; g.beginPath(); g.arc(px, py, R, 0, 7); g.fill(); g.stroke(); }
    g.save(); g.translate(wx, wy); g.fillStyle = "#c98d4b"; g.strokeStyle = "#5d3c17"; g.lineWidth = 3; g.beginPath(); g.rect(-22, -20, 44, 40); g.fill(); g.stroke();
    g.font = "24px system-ui"; g.textAlign = "center"; g.textBaseline = "middle"; g.fillText(ICON[crate.icon], 0, 2); g.restore();
    g.globalAlpha = 1; g.restore();
    // battery
    const total = Math.max(0, i1) + Math.max(0, i2), bw = w - 24, top = y + 12;
    g.font = "700 10px 'JetBrains Mono', monospace"; g.textBaseline = "alphabetic"; g.textAlign = "left";
    g.fillStyle = "#23232f"; g.fillRect(x + 12, top, bw, 9);
    const k = bw / 125; let px = x + 12;
    [[i1, colors[0]], [i2, colors[1]]].forEach(([i, c]) => { const d = Math.max(0, i) * k; g.fillStyle = c; g.fillRect(px, top, d, 9); px += d; });
    g.fillStyle = "#9c9aa6"; g.fillText(dark ? "BROWNOUT. REBOOTING…" : `BATTERY ${Math.round(total)} A`, x + 12, top + 23);
    g.textAlign = "right"; g.font = "700 20px 'JetBrains Mono', monospace"; g.fillStyle = dark ? "#ff5a5a" : "#f3f1ea"; if (clock != null) g.fillText(clock, x + w - 12, top + 31);
  }
  const look = () => { const r = $("#rig").getBoundingClientRect(); if (r.top < 0 || r.bottom > innerHeight) $("#rig").scrollIntoView({ block: "start", behavior: calm ? "auto" : "smooth" }); };
  const IDLE = [0, 0, 12.6, 0, 0, 0];
  function fit() { const d = Math.min(2, devicePixelRatio || 1), w = cv.clientWidth, h = cv.clientHeight; cv.width = w * d; cv.height = h * d; g.setTransform(d, 0, 0, d, 0, 0); return [w, h]; }
  const colorsFor = i => [INK[who("S", i)], INK[who("W", i)]];
  function idle() { const [w, h] = fit(); g.clearRect(0, 0, w, h); const i = st.at; draw(0, 0, w, h, crates[i], IDLE, i === DUEL ? [INK[me], INK[me]] : colorsFor(i)); }
  addEventListener("resize", () => { if (!playing) (last || idle)(); });

  /* lanes: [{res, colors}] - one for a run, two side by side for the duel race. Half speed, because it is over in two seconds. */
  function replay(lanes, done) {
    const [w, h] = fit(), n = lanes.length, end = Math.max(...lanes.map(l => l.res.frames.length)), t0 = performance.now();
    const token = playing = {};
    const paint = k => { g.clearRect(0, 0, w, h); lanes.forEach((l, i) => { const f = l.res.frames[Math.min(k, l.res.frames.length - 1)]; draw(w / n * i, 0, w / n, h, crates[st.at], f, l.colors, Math.min(l.res.time, k / 60).toFixed(2)); }); };
    const finish = () => { paint(end); playing = null; last = () => { const [W2, H2] = fit(); g.clearRect(0, 0, W2, H2); lanes.forEach((l, i) => draw(W2 / n * i, 0, W2 / n, H2, crates[st.at], l.res.frames[l.res.frames.length - 1], l.colors, l.res.time.toFixed(2))); }; done(); };
    if (calm) return finish();
    (function loop(t) { if (playing !== token) return; const k = Math.floor((t - t0) / 1000 * 30); if (k >= end + 8) return finish(); paint(Math.max(0, Math.min(k, end))); requestAnimationFrame(loop); })(t0);
  }

  // ---------------------------------------------------------------- controls
  function bar(label, val, need, max, text) {
    const b = el("div", "bar"), ok = need == null || val >= need;
    b.innerHTML = `<span>${label}</span><div class="track"><i style="width:${Math.min(100, val / max * 100)}%"></i>${need != null ? `<u style="left:${Math.min(100, need / max * 100)}%"></u>` : ""}</div><em></em>`;
    b.classList.toggle("bad", !ok); $("em", b).textContent = text; return b;
  }
  function joint(i, role, onChange, wristGear) {
    const c = crates[i], box = el("div", `joint ${i === DUEL ? me : who(role, i)}`), set = setOf(i, role);
    box.append(el("h3", "", `${i === DUEL ? "" : "2. "}Set the ${role === "S" ? "shoulder" : "wrist"}`));
    const bars = el("div", "bars");
    const paint = () => {
      const s = B.settings(...set), need = role === "S" ? B.shoulderNeeds(c, wristGear ? wristGear() : 90) : B.wristNeeds(c), max = need * 2.6;
      bars.replaceChildren(
        bar("MUSCLE", B.strength(s), need, max, B.strength(s) < need ? "too weak" : B.strength(s) < need * 1.12 ? "barely" : "enough"),
        bar("SPEED", B.topSpeed(s), null, 8, `${B.topSpeed(s).toFixed(1)} rad/s`));
      onChange();
    };
    [["Gearing", 0, s => `${s.gear}:1`, "Higher is stronger, slower, lands softer"], ["Current limit", 1, s => `${s.amps} amps`, "More is stronger, drains the shared battery"]].forEach(([label, k, show, why]) => {
      const l = el("label", "toy-slider"); l.innerHTML = "<span></span><output></output><input type=range min=0 max=31><small></small>";
      const [sp, o, inp, sm] = l.children; sp.textContent = label; sm.textContent = why; inp.value = set[k];
      const go = () => { set[k] = +inp.value; o.textContent = show(B.settings(...set)); save(); paint(); };
      inp.oninput = go; o.textContent = show(B.settings(...set)); box.append(l);
    });
    box.append(bars); paint(); box.refresh = paint; return box;
  }
  const secret = (role, c) => role === "S"
    ? `The battery trips if you two pull more than ${c.trip} amps together.`
    : c.soft ? `It's fragile. If either joint is still moving faster than ${+c.soft.toFixed(2)} rad/s when it lands, it breaks.` : "It's indestructible. Land it as hard as you like.";

  function explain(r, i) {
    if (r.ok) return r.trips ? "Made it, with a brownout on the way. There's time to find." : "On the shelf.";
    if (r.fail === "stall") return (r.done[0] === null && r.done[1] === null ? "Neither joint got there." : `The ${r.done[0] === null ? "shoulder" : "wrist"} never got there.`) + " Needs more muscle. That one's free.";
    if (r.fail === "brownout") return `Three brownouts and the robot gave up. You asked for ${B.settings(...setOf(i, "S")).amps + B.settings(...setOf(i, "W")).amps} amps between you.`;
    return `Smashed. The ${r.hits[0] > crates[i].soft ? "shoulder" : "wrist"} landed at ${(r.hits[0] > crates[i].soft ? r.hits[0] : r.hits[1]).toFixed(2)} rad/s. Higher gearing lands softer.`;
  }
  const VERDICT = { stall: "STUCK", brownout: "BROWNOUT", smash: "SMASHED" };

  function result(r, i) {
    const out = $("#out"); out.className = "out " + (r.ok ? "ok" : "bad"); out.replaceChildren(el("b", "", r.ok ? fmt(r.time) : VERDICT[r.fail]), el("p", "", explain(r, i)));
    out.scrollIntoView({ block: "nearest", behavior: calm ? "auto" : "smooth" });
  }
  function log(i, r) {
    if (r.fail === "stall") return;                    // a stuck arm is free: nothing left the ground
    (st.log[i] ||= []).push(r.ok ? r.time : r.fail);
    if (r.ok) st.best[i] = Math.min(st.best[i] ?? 99, r.time);
    save();
  }
  function tries(i) {
    const row = el("div", "tries"); row.append(el("span", "", i === DUEL ? "Test lifts" : "Runs")); const l = st.log[i] || [];
    for (let k = 0; k < Math.max(i === DUEL ? RUNS + 2 : RUNS, l.length); k++) row.append(el("i", l[k] == null ? "" : typeof l[k] === "number" ? "ok" : "bad", l[k] == null ? k + 1 : typeof l[k] === "number" ? fmt(l[k]) : VERDICT[l[k]].toLowerCase()));
    return row;
  }

  // ---------------------------------------------------------------- screens
  function codeBox(text) {
    const b = el("button", "code"); b.type = "button"; b.setAttribute("aria-label", `Your code: ${text.split("").join(" ")}. Tap to copy.`);
    text.split("").forEach(ch => b.append(el("span", "", ch)));
    b.onclick = () => navigator.clipboard?.writeText(text).then(() => { b.classList.add("copied"); setTimeout(() => b.classList.remove("copied"), 900); }, () => {});
    return b;
  }

  function coop(i) {
    const mine = roleOf(me, i), theirs = mine === "S" ? "W" : "S", c = crates[i], stage = $("#stage");
    const card = el("div", "secret " + me); card.append(el("span", "", `1. Only you know this. Tell ${NAME[other()]}.`), el("p", "", secret(mine, c)));
    const codeWrap = el("div", "codes"), left = el("div"), right = el("form");
    left.append(el("span", "", `3. Your settings, as a code. Read it to ${NAME[other()]}`)); const slot = el("div"); left.append(slot);
    right.innerHTML = `<label for="their"></label><input id="their" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="8" placeholder="${theirs}···"><p class="err" role="alert"></p>`;
    $("label", right).textContent = `Type ${NAME[other()]}'s code`;
    const input = $("input", right), err = $(".err", right), go = el("button", "go", "4. Both lift"); go.type = "submit"; right.append(go);
    const j = joint(i, mine, () => slot.replaceChildren(codeBox(B.encode(mine, ...setOf(i, mine), i))));
    right.onsubmit = e => {
      e.preventDefault(); const d = B.decode(input.value, theirs, i); err.textContent = d.error || ""; if (d.error) return input.focus();
      st.set[`${i}${theirs}`] = [d.g, d.a]; save();
      const S = B.settings(...setOf(i, "S")), W = B.settings(...setOf(i, "W")), r = B.run(c, S, W);
      go.disabled = true; $("#out").className = "out"; $("#out").replaceChildren(el("p", "", "Lifting…")); look();
      replay([{ res: r, colors: colorsFor(i) }], () => { log(i, r); go.disabled = false; input.value = ""; result(r, i); $(".tries", stage).replaceWith(tries(i)); pips(); next(i); });
    };
    codeWrap.append(left, right);
    stage.replaceChildren(card, j, codeWrap, tries(i)); next(i);
  }
  function next(i) {
    $("#next")?.remove(); if ((st.log[i] || []).length < RUNS && st.best[i] == null) return;
    const n = el("div", "next"); n.id = "next"; const b = B.solve(crates[i]);
    const enough = (st.log[i] || []).length >= RUNS;
    n.append(el("p", "", enough ? `Best of ${RUNS}: ${st.best[i] ? fmt(st.best[i]) : "never landed it"}. A solver got ${fmt(b.time)}.` : `${fmt(st.best[i])} so far. ${RUNS - st.log[i].length} run${RUNS - st.log[i].length === 1 ? "" : "s"} left to beat it.`));
    const btn = el("button", "go", i === 1 ? "Swap jobs →" : i === 3 ? "Now duel →" : "Next crate →"); btn.type = "button"; btn.onclick = () => show(i + 1); n.append(btn); $("#stage").append(n);
  }

  function duel() {
    const c = crates[DUEL], stage = $("#stage"), card = el("div", "secret " + me);
    card.append(el("span", "", "You run the whole arm. Keep your settings secret until you have a time."), el("p", "", `Stay under ${c.trip} amps in total. Land slower than ${+c.soft.toFixed(2)} rad/s. ${RUNS + 2} test lifts, then trade codes.`));
    const test = el("button", "go", "Test lift"); test.type = "button";
    const js = joint(DUEL, "S", () => {}, () => B.settings(...setOf(DUEL, "W")).gear), jw = joint(DUEL, "W", () => js.refresh?.());
    const mine = () => { const w = $("#mine"); if (st.duel.p) w.replaceChildren(el("span", "", `Your best: ${fmt(st.duel.t)}. Read this out:`), codeBox(B.encode("S", ...st.duel.p.slice(0, 2), DUEL) + B.encode("W", ...st.duel.p.slice(2), DUEL))); else w.replaceChildren(el("span", "", "Land one test lift to get your duel code.")); };
    const left = () => { const n = RUNS + 2 - (st.log[DUEL] || []).length; test.textContent = n > 0 ? `Test lift (${n} left)` : "Out of test lifts"; test.disabled = n <= 0; };
    test.onclick = () => {
      const p = [...setOf(DUEL, "S"), ...setOf(DUEL, "W")], r = B.run(c, B.settings(p[0], p[1]), B.settings(p[2], p[3])); test.disabled = true; $("#out").className = "out"; $("#out").replaceChildren(el("p", "", "Lifting…"));
      look();
      replay([{ res: r, colors: [INK[me], INK[me]] }], () => { log(DUEL, r); if (r.ok && r.time < (st.duel.t ?? 99)) { st.duel.t = r.time; st.duel.p = p; save(); } result(r, DUEL); $(".tries", stage).replaceWith(tries(DUEL)); left(); mine(); pips(); });
    };
    const f = el("form", "race"); f.innerHTML = `<label for="rival"></label><input id="rival" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="12" placeholder="S···W···"><p class="err" role="alert"></p>`;
    $("label", f).textContent = `Type ${NAME[other()]}'s duel code`; const go = el("button", "go", "Race"); go.type = "submit"; f.append(go);
    f.onsubmit = e => {
      e.preventDefault(); const t = $("input", f).value.replace(/[^0-9a-z]/gi, ""), a = B.decode(t.slice(0, 4), "S", DUEL), b = B.decode(t.slice(4), "W", DUEL), err = $(".err", f);
      err.textContent = !st.duel.p ? "Land one of your own first." : t.length !== 8 ? "Duel codes are 8 characters." : a.error || b.error || ""; if (err.textContent) return;
      const P = st.duel.p, r1 = B.run(c, B.settings(P[0], P[1]), B.settings(P[2], P[3])), r2 = B.run(c, B.settings(a.g, a.a), B.settings(b.g, b.a));
      const lanes = [{ res: r1, colors: [INK[me], INK[me]] }, { res: r2, colors: [INK[other()], INK[other()]] }]; $("#out").replaceChildren(el("p", "", "Racing…")); if (me === "nick") lanes.reverse();   // Dad's always on the left, on both screens
      look();
      replay(lanes, () => { st.duel.them = r2.ok ? r2.time : 99; save(); finale(); });
    };
    const m = el("div", "minebox"); m.id = "mine"; stage.replaceChildren(card, js, jw, test, tries(DUEL), m, f); left(); mine(); if (st.duel.them) finale();
  }

  function finale() {
    const mine = st.duel.t, them = st.duel.them, out = $("#out"), win = mine === them ? null : mine < them ? me : other();
    const times = [0, 1, 2, 3].map(i => st.best[i]), team = times.every(Boolean) ? times.reduce((a, b) => a + b) : null;
    const T = { [me]: mine, [other()]: them };
    const line = [`BROWNOUT ${DATE}`, team ? `Team: ${times.map(fmt).join(" + ")} = ${fmt(team)}` : times.some(Boolean) ? `Team: ${times.filter(Boolean).length}/4 crates` : null, `Duel: Dad ${T.dad < 99 ? fmt(T.dad) : "smashed"} · Nick ${T.nick < 99 ? fmt(T.nick) : "smashed"}`].filter(Boolean).join("\n");
    $("#rig").classList.add("free"); $("#rig").scrollIntoView({ block: "start" }); out.className = "out ok " + (win || ""); out.replaceChildren(el("b", "", win ? `${NAME[win].toUpperCase()} WINS` : "DEAD HEAT"), el("pre", "", line));
    const c = el("button", "go", "Copy the scoreboard"); c.type = "button"; c.onclick = () => navigator.clipboard?.writeText(line).then(() => { c.textContent = "Copied"; }, () => {}); out.append(c);
    out.append(el("p", "solver", `A solver got ${fmt(B.solve(crates[DUEL]).time)} on this one.`));
  }

  function pips() {
    $("#pips").replaceChildren(...crates.map((c, i) => { const b = el("button", (i === st.at ? "on " : "") + (st.best[i] || (i === DUEL && st.duel.t) ? "done" : "")); b.type = "button"; b.textContent = i === DUEL ? "DUEL" : ICON[c.icon]; b.setAttribute("aria-label", i === DUEL ? "Duel" : `Crate ${i + 1}: ${c.name}`); b.onclick = () => show(i); return b; }));
  }
  function show(i) {
    st.at = i; save(); playing = null; last = null; $("#rig").classList.remove("free"); $("#out").className = "out"; $("#out").replaceChildren(el("p", "", i === DUEL ? "Try things. Break things. Your fastest lift is the one that races." : (st.log[i] || []).length ? "" : ""));
    const c = crates[i]; $("#crate").textContent = i === DUEL ? "Duel: mystery crate" : `Crate ${i + 1}: ${c.name}`;
    $("#job").textContent = i === DUEL ? "One arm each. Fastest clean lift wins." : `${c.kg} kg. You're the ${roleOf(me, i) === "S" ? "shoulder" : "wrist"}, ${NAME[other()]} is the ${roleOf(me, i) === "S" ? "wrist" : "shoulder"}.`;
    $("#quick").hidden = i !== 0 || (st.log[0] || []).length > 0; pips(); idle(); i === DUEL ? duel() : coop(i); $("#game").scrollIntoView({ block: "start" });
  }
  function start(w) {
    me = w; try { localStorage.setItem("wire-who", JSON.stringify(w)); } catch {}
    document.querySelectorAll(".who").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.who === w)));
    $("#game").hidden = false; show(st.at);
  }
  $("#quick").onclick = () => show(DUEL);
  document.querySelectorAll(".who").forEach(b => b.addEventListener("click", () => start(b.dataset.who)));
  if (me) { document.querySelectorAll(".who").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.who === me))); if (Object.keys(st.log).length) start(me); }
})();
