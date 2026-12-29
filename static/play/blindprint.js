/* BLINDPRINT: one sees a drawing, the other draws it from words. Both pages know the drawing (it comes from the date),
   the drawer's just doesn't show it until they're done. */
(function (root) {
  // 100 x 100 line drawings: numbers are polyline points, {c:[x,y,r]} is a circle
  const A = {
    rocket: [[50, 8, 66, 34, 66, 74, 34, 74, 34, 34, 50, 8], [34, 56, 18, 82, 34, 74], [66, 56, 82, 82, 66, 74], [42, 74, 50, 94, 58, 74], { c: [50, 42, 8] }],
    fish: [[18, 50, 34, 30, 58, 28, 74, 48, 58, 68, 34, 68, 18, 50], [74, 48, 92, 30, 92, 68, 74, 48], { c: [34, 46, 3] }, [46, 28, 56, 12, 62, 30]],
    mug: [[20, 24, 20, 84, 66, 84, 66, 24, 20, 24], [66, 38, 84, 38, 84, 66, 66, 66], [32, 16, 38, 6], [48, 16, 54, 6]],
    robot: [[24, 28, 76, 28, 76, 72, 24, 72, 24, 28], [50, 28, 50, 12], { c: [50, 9, 4] }, { c: [38, 45, 6] }, { c: [62, 45, 6] }, [36, 62, 64, 62], [24, 48, 12, 48], [76, 48, 88, 48]],
    boat: [[12, 66, 88, 66, 74, 86, 26, 86, 12, 66], [48, 66, 48, 12, 80, 58, 48, 58], [42, 58, 42, 24, 20, 58, 42, 58]],
    crane: [[30, 92, 30, 14, 90, 14], [12, 92, 48, 92], [30, 34, 50, 14], [78, 14, 78, 52], [66, 52, 90, 52, 90, 74, 66, 74, 66, 52], [30, 14, 12, 24]],
    snail: [{ c: [44, 50, 24] }, { c: [44, 50, 12] }, [10, 80, 80, 80, 90, 52, 82, 44], [24, 66, 10, 80], [82, 44, 76, 30], [90, 52, 96, 34]],
    house: [[18, 46, 50, 16, 82, 46], [24, 42, 24, 86, 76, 86, 76, 42], [44, 86, 44, 62, 58, 62, 58, 86], [66, 30, 66, 14, 74, 14, 74, 38], [30, 52, 40, 52, 40, 60, 30, 60, 30, 52]],
    key: [{ c: [26, 40, 17] }, { c: [26, 40, 6] }, [42, 45, 90, 62], [74, 57, 69, 72], [84, 60, 80, 73]],
    lamp: [[30, 90, 70, 90], [50, 90, 50, 78, 24, 50, 58, 22], [44, 12, 72, 32, 78, 50, 38, 24, 44, 12], { c: [66, 44, 5] }],
    cactus: [[42, 90, 42, 16, 58, 16, 58, 90], [42, 60, 22, 60, 22, 36], [58, 48, 78, 48, 78, 26], [26, 90, 74, 90]],
    bike: [{ c: [24, 66, 17] }, { c: [76, 66, 17] }, [24, 66, 42, 38, 68, 38, 76, 66], [42, 38, 50, 66, 68, 38], [24, 66, 50, 66], [36, 32, 48, 32], [68, 38, 64, 26, 74, 24]],
  };
  function lineup(date) {
    let s = [...String(date)].reduce((h, c) => (h * 33 + c.charCodeAt(0)) >>> 0, 9001);
    const rnd = () => (s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32;
    return Object.keys(A).map(k => [rnd(), k]).sort((a, b) => a[0] - b[0]).slice(0, 6).map(([, name]) => ({ name, flip: rnd() < .5 }));
  }
  /* Everything becomes dots about 1 unit apart, so scoring is only distances. */
  function dots(strokes) {
    const out = [];
    for (const st of strokes) for (let i = 0; i < st.length - 1; i++) { const [x, y] = st[i], [X, Y] = st[i + 1], n = Math.max(1, Math.ceil(Math.hypot(X - x, Y - y))); for (let k = 0; k <= n; k++) out.push([x + (X - x) * k / n, y + (Y - y) * k / n]); }
    return out;
  }
  function strokes({ name, flip }) {
    return A[name].map(p => {
      const pts = Array.isArray(p) ? p.reduce((a, v, i) => (i % 2 ? a[a.length - 1].push(v) : a.push([v]), a), []) : Array.from({ length: 41 }, (_, i) => [p.c[0] + p.c[2] * Math.cos(i / 40 * 2 * Math.PI), p.c[1] + p.c[2] * Math.sin(i / 40 * 2 * Math.PI)]);
      return flip ? pts.map(([x, y]) => [100 - x, y]) : pts;
    });
  }
  /* Overlap after lining the two up, so being a bit high or a bit big isn't fatal. Extra scribble costs as much as missing lines. */
  function score(target, drawn) {
    const T = dots(target), D = dots(drawn); if (D.length < 10) return 0;
    const box = P => { const xs = P.map(p => p[0]), ys = P.map(p => p[1]), a = Math.min(...xs), b = Math.max(...xs), c = Math.min(...ys), d = Math.max(...ys); return [(a + b) / 2, (c + d) / 2, Math.max(b - a, d - c, 1)]; };
    const t = box(T), d = box(D), k = t[2] / d[2], M = D.map(([x, y]) => [(x - d[0]) * k + t[0], (y - d[1]) * k + t[1]]);
    const near = (P, Q) => P.reduce((n, p) => { let m = 1e9; for (const q of Q) { const e = (p[0] - q[0]) ** 2 + (p[1] - q[1]) ** 2; if (e < m) m = e; } return n + Math.max(0, 1 - Math.max(0, Math.sqrt(m) - 3) / 6); }, 0) / P.length;
    const thin = P => P.filter((_, i) => i % Math.ceil(P.length / 400) === 0), a = near(thin(T), M), b = near(thin(M), T);
    const ink = Math.min(1, 1.35 * T.length / M.length);          // filling the page with scribble hits every line, so ink has a budget
    return Math.round(100 * (2 * a * b / (a + b || 1)) ** 1.3 * ink);
  }
  if (typeof module !== "undefined" && module.exports) { module.exports = { lineup, strokes, score }; return; }

  // ------------------------------------------------------------ screen
  const $ = s => document.querySelector(s), app = $("#play"), DATE = app.dataset.date, KEY = `blindprint-${DATE}`, cards = lineup(DATE), NAME = { dad: "Dad", nick: "Nick" };
  const load = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } }, save = () => { try { localStorage.setItem(KEY, JSON.stringify(st)); } catch {} };
  const st = Object.assign({ at: 0, mine: {}, theirs: {} }, load(KEY, {})); let me = load("wire-who", null), ink = [], tick = null, live = null;
  const cv = $("#paper"), g = cv.getContext("2d"), css = n => getComputedStyle(document.documentElement).getPropertyValue(n).trim();
  const drawer = i => i < 3 ? "nick" : "dad", other = () => me === "dad" ? "nick" : "dad";
  function paint(list, color, wd, clear) { const d = Math.min(2, devicePixelRatio || 1), w = cv.clientWidth; if (clear) { cv.width = cv.height = w * d; } g.setTransform(w * d / 100, 0, 0, w * d / 100, 0, 0); g.strokeStyle = color; g.lineWidth = wd; g.lineCap = g.lineJoin = "round"; list.forEach(p => { g.beginPath(); p.forEach(([x, y], i) => i ? g.lineTo(x, y) : g.moveTo(x, y)); g.stroke(); }); }
  const pos = e => { const b = cv.getBoundingClientRect(); return [(e.clientX - b.left) / b.width * 100, (e.clientY - b.top) / b.height * 100]; };
  cv.addEventListener("pointerdown", e => { if (!live) return; cv.setPointerCapture(e.pointerId); ink.push([pos(e)]); live = "down"; clock(); });
  cv.addEventListener("pointermove", e => { if (live !== "down") return; ink[ink.length - 1].push(pos(e)); paint(ink, css(`--${me}`), 1.6, true); });
  ["pointerup", "pointercancel"].forEach(t => cv.addEventListener(t, () => { if (live) live = "up"; }));
  function clock() { if (tick) return; let left = 90; tick = setInterval(() => { $("#clock").textContent = --left; if (left <= 0) reveal(); }, 1000); }
  const stop = () => { clearInterval(tick); tick = null; };
  function reveal() {
    stop(); live = null; const T = strokes(cards[st.at]), s = score(T, ink); st.mine[st.at] = Math.max(st.mine[st.at] || 0, s); save();
    paint(T, "rgba(255,210,63,.95)", 1, true); paint(ink, css(`--${me}`), 1.6); $("#clock").textContent = "";
    $("#out").className = "out ok"; $("#out").innerHTML = "<b></b><p></p>"; $("#out b").textContent = `${s}/100`; $("#out p").textContent = `It was a ${cards[st.at].name}. Yellow is the original. Hold it up to the camera, then tell ${NAME[other()]} your score.`; controls(true);
  }
  function controls(done) {
    const box = $("#stage"), i = st.at, b = (t, f, c = "go") => { const n = document.createElement("button"); n.type = "button"; n.className = c; n.textContent = t; n.onclick = f; box.append(n); return n; };
    box.replaceChildren();
    if (drawer(i) === me) { if (!done) { b("Undo", () => { ink.pop(); paint(ink, css(`--${me}`), 1.6, true); }, "toy-btn"); b("Done, show me", () => ink.length && reveal()); return; } }
    else {
      const f = document.createElement("form"); f.className = "race"; f.innerHTML = `<label for="sc"></label><input id="sc" inputmode="numeric" maxlength="3" autocomplete="off">`; f.firstChild.textContent = `${NAME[other()]}'s score for this one`; f.lastChild.value = st.theirs[i] ?? "";
      f.lastChild.oninput = e => { const v = parseInt(e.target.value, 10); if (v >= 0 && v <= 100) st.theirs[i] = v; else delete st.theirs[i]; save(); total(); }; f.onsubmit = e => e.preventDefault(); box.append(f);
    }
    if (i < 5) b(i === 2 ? "Swap jobs →" : "Next drawing →", () => show(i + 1)); total();
  }
  function total() {
    const sum = o => Object.values(o).reduce((a, b) => a + b, 0), n = Object.keys(st.mine).length + Object.keys(st.theirs).length;
    $("#total").textContent = n ? `Dad ${sum(me === "dad" ? st.mine : st.theirs)} · Nick ${sum(me === "nick" ? st.mine : st.theirs)}${n === 6 ? (sum(st.mine) === sum(st.theirs) ? ". Dead heat." : `. ${NAME[sum(st.mine) > sum(st.theirs) ? me : other()]} takes it.`) : ""}` : "";
  }
  function show(i) {
    stop(); st.at = i; save(); ink = []; $("#out").className = "out"; $("#out").replaceChildren(); const mine = drawer(i) === me; live = mine ? "up" : null;
    $("#crate").textContent = `Drawing ${i + 1} of 6`; $("#job").textContent = mine ? `${NAME[other()]} can see it. Ask anything. 90 seconds from your first line.` : `Only you can see this. Describe it to ${NAME[other()]}. Don't say what it is.`;
    cv.style.touchAction = mine ? "none" : "auto"; paint(mine ? [] : strokes(cards[i]), css("--yellow"), 1.6, true); $("#clock").textContent = mine ? "90" : ""; controls(false);
  }
  function start(w) { me = w; try { localStorage.setItem("wire-who", JSON.stringify(w)); } catch {} document.querySelectorAll(".who").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.who === w))); $("#game").hidden = false; show(st.at); }
  document.querySelectorAll(".who").forEach(b => b.addEventListener("click", () => start(b.dataset.who)));
  if (me) document.querySelectorAll(".who").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.who === me)));
})(typeof window !== "undefined" ? window : globalThis);
