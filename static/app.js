/* The Dad & Nick Wire: reactions, "who am I", and the build timer.
   Reactions go to Supabase when site.yml has supabase_url + supabase_anon_key,
   otherwise they stay in this browser's localStorage. */
(function () {
  const CFG = window.WIRE || {};
  const ISSUE = document.querySelector("[data-issue]")?.dataset.issue;
  const store = {
    get(k, d) { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } },
    set(k, v) { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} },
  };

  // ---------- who am I ----------
  let who = store.get("wire-who", null);
  const whoBtns = document.querySelectorAll(".who");
  function paintWho() { whoBtns.forEach(b => b.setAttribute("aria-pressed", String(b.dataset.who === who))); }
  whoBtns.forEach(b => b.addEventListener("click", () => { who = b.dataset.who; store.set("wire-who", who); paintWho(); paintAll(); }));
  paintWho();

  // ---------- reactions ----------
  // state: { "<item>|<emoji>": ["dad","nick"] }
  let state = {};
  const remote = Boolean(CFG.supabaseUrl && CFG.supabaseKey);
  const api = (path, opts = {}) => fetch(`${CFG.supabaseUrl}/rest/v1/${path}`, {
    ...opts,
    headers: {
      apikey: CFG.supabaseKey,
      // legacy anon keys are JWTs and go in Authorization too; new sb_publishable_ keys must not
      ...(CFG.supabaseKey.startsWith("eyJ") ? { Authorization: `Bearer ${CFG.supabaseKey}` } : {}),
      "Content-Type": "application/json", ...(opts.headers || {}),
    },
  });
  const localKey = () => `wire-reactions-${ISSUE}`;

  async function load() {
    if (!ISSUE) return;
    if (remote) {
      try {
        const r = await api(`wire_reactions?issue=eq.${encodeURIComponent(ISSUE)}&select=item_id,emoji,who`);
        if (r.ok) {
          state = {};
          for (const row of await r.json()) (state[`${row.item_id}|${row.emoji}`] ||= []).push(row.who);
        }
      } catch (e) { console.warn("reactions offline", e); }
    } else {
      state = store.get(localKey(), {});
    }
    paintAll();
  }

  function paintAll() {
    document.querySelectorAll(".reacts").forEach(box => {
      const item = box.dataset.item;
      box.querySelectorAll(".react").forEach(btn => {
        const list = state[`${item}|${btn.dataset.emoji}`] || [];
        btn.classList.toggle("mine", !!who && list.includes(who));
        btn.querySelector("i").innerHTML = list.map(w => `<b class="${w[0]}">${w[0].toUpperCase()}</b>`).join("");
        btn.title = list.length ? list.join(" + ") : "React";
      });
    });
  }

  async function toggle(item, emoji, btn) {
    if (!who) {
      const box = document.querySelector(".whoami");
      box.classList.remove("nudge"); void box.offsetWidth; box.classList.add("nudge");
      box.scrollIntoView({ behavior: "smooth", block: "center" });
      return;
    }
    const key = `${item}|${emoji}`;
    const list = state[key] || [];
    const on = !list.includes(who);
    state[key] = on ? [...list, who] : list.filter(w => w !== who);
    btn.classList.remove("pop"); void btn.offsetWidth; if (on) btn.classList.add("pop");
    paintAll();
    if (!remote) { store.set(localKey(), state); return; }
    const row = { issue: ISSUE, item_id: item, emoji, who };
    try {
      if (on) {
        await api("wire_reactions?on_conflict=issue,item_id,emoji,who", { method: "POST", headers: { Prefer: "resolution=ignore-duplicates,return=minimal" }, body: JSON.stringify(row) });
      } else {
        const q = Object.entries(row).map(([k, v]) => `${k}=eq.${encodeURIComponent(v)}`).join("&");
        await api(`wire_reactions?${q}`, { method: "DELETE" });
      }
    } catch (e) { console.warn("reaction not saved", e); }
  }

  document.addEventListener("click", e => {
    const btn = e.target.closest(".react");
    if (btn) toggle(btn.closest(".reacts").dataset.item, btn.dataset.emoji, btn);
  });
  load();

  // ---------- 30-minute timer ----------
  document.querySelectorAll(".timer").forEach(t => {
    const face = t.querySelector(".timer-face");
    const total = Number(t.dataset.seconds) || 1800;
    let left = total, tick = null;
    const fmt = s => `${String(Math.floor(s / 60)).padStart(2, "0")}:${String(s % 60).padStart(2, "0")}`;
    const go = t.querySelector('[data-t="go"]');
    t.querySelector('[data-t="reset"]').onclick = () => { clearInterval(tick); tick = null; left = total; face.textContent = fmt(left); go.textContent = "Start"; t.classList.remove("done"); };
    go.onclick = () => {
      if (tick) { clearInterval(tick); tick = null; go.textContent = "Resume"; return; }
      go.textContent = "Pause";
      tick = setInterval(() => {
        left = Math.max(0, left - 1); face.textContent = fmt(left);
        if (!left) { clearInterval(tick); tick = null; go.textContent = "Start"; t.classList.add("done"); face.textContent = "TIME!"; }
      }, 1000);
    };
  });
})();
