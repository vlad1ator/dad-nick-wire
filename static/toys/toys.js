/* Toy loader. A story with "toy": {"id": "wobble", "params": {...}} gets
     <div class="toy" data-toy="wobble" data-params='{...}'>
   and this file lazy-loads static/toys/wobble.js when it is about to scroll into view.

   A toy file is:  WireToy("wobble", (el, params, kit) => { ...; return { step(dt, now) {} } })
   kit.canvas(h)   crisp canvas that fills the cabinet screen; kit.size() -> {w, h}
   kit.button / kit.slider / kit.readout   controls styled for the cabinet, thumb-sized
   kit.calm        true when the reader prefers reduced motion: never move on your own
   step() runs only while the toy is on screen, so an idle page costs nothing. */
(function () {
  const defs = {}, waiting = {};
  const here = document.currentScript.src.replace(/toys\.js.*$/, "");
  const query = (document.currentScript.src.match(/\?.*$/) || [""])[0];
  window.WireToy = (id, make) => { defs[id] = make; (waiting[id] || []).forEach(f => f()); };
  const calm = matchMedia("(prefers-reduced-motion: reduce)").matches;

  function kitFor(el) {
    const screen = el.querySelector(".toy-screen"), panel = el.querySelector(".toy-panel");
    let cv, g, w = 0, h = 0, wantH = 300, onResize = () => {};
    const fit = () => {
      w = screen.clientWidth; h = typeof wantH === "function" ? wantH(w) : wantH;
      const d = Math.min(2, devicePixelRatio || 1);
      cv.width = w * d; cv.height = h * d; cv.style.height = h + "px"; g.setTransform(d, 0, 0, d, 0, 0); onResize();
    };
    const add = (tag, cls, parent = panel) => { const n = document.createElement(tag); n.className = cls; parent.appendChild(n); return n; };
    return {
      calm, add, size: () => ({ w, h }),
      css: n => getComputedStyle(document.documentElement).getPropertyValue(n).trim(),
      canvas(height, label) {
        wantH = height; cv = add("canvas", "", screen); g = cv.getContext("2d");
        cv.setAttribute("role", "img"); cv.setAttribute("aria-label", label);
        fit(); new ResizeObserver(() => { if (screen.clientWidth !== w) fit(); }).observe(screen);
        return { cv, g, onResize: f => { onResize = f; } };
      },
      button(text, fn) { const b = add("button", "toy-btn"); b.type = "button"; b.textContent = text; b.onclick = () => fn(b); return b; },
      slider(text, min, max, value, fn, stepBy = 1) {
        const l = add("label", "toy-slider"); l.innerHTML = "<span></span><output></output><input type=range>";
        const [s, o, i] = l.children; s.textContent = text; Object.assign(i, { min, max, step: stepBy, value });
        const go = () => { o.textContent = fn(+i.value) ?? i.value; }; i.addEventListener("input", go); go(); return i;
      },
      readout(text, cls = "") { const r = add("div", "toy-read " + cls); r.innerHTML = "<span></span><b></b>"; r.firstChild.textContent = text; return v => { r.lastChild.textContent = v; }; },
      say: t => { el.querySelector(".toy-say").textContent = t; },
    };
  }

  function mount(el) {
    const id = el.dataset.toy;
    const go = () => {
      let toy; const params = JSON.parse(el.dataset.params || "{}");
      try { toy = defs[id](el, params, kitFor(el)) || {}; } catch (e) { console.error(e); el.hidden = true; return; }
      if (!toy.step) return;
      let on = false, last = 0;
      const loop = t => { if (!on) return; toy.step(Math.min(.05, (t - last) / 1000), t); last = t; requestAnimationFrame(loop); };
      new IntersectionObserver(([e]) => { const was = on; on = e.isIntersecting; if (on && !was) { last = performance.now(); requestAnimationFrame(loop); } }).observe(el);
    };
    if (defs[id]) return go();
    if (waiting[id]) return waiting[id].push(go);
    waiting[id] = [go];
    const s = document.createElement("script"); s.src = here + id + ".js" + query; s.onerror = () => { el.hidden = true; }; document.head.appendChild(s);
  }
  const io = new IntersectionObserver(es => es.forEach(e => { if (e.isIntersecting) { io.unobserve(e.target); mount(e.target); } }), { rootMargin: "500px" });
  document.querySelectorAll("[data-toy]").forEach(el => io.observe(el));
})();
