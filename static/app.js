/* The Dad & Nick Wire: reactions, "who am I", and anything dropped since the last build.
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
        btn.classList.toggle("lit", list.length > 0);
        btn.setAttribute("aria-pressed", String(!!who && list.includes(who)));
        btn.querySelector("i").innerHTML = list.map(w => w === "dad" ? '<b class="d">P1</b>' : '<b class="n">P2</b>' ).join("");
        btn.title = list.length ? list.join(" + ") : "";
      });
    });
  }

  async function toggle(item, emoji, btn) {
    if (!who) {
      const box = document.querySelector(".players");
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

  // ---------- picks and tracks dropped since this page was built ----------
  // Everything here came through a form, so it's only ever set as text, and links must be https.
  const safe = u => { try { return new URL(u).protocol === "https:" ? u : null; } catch { return null; } };
  async function drops() {
    const week = document.querySelector("[data-week]")?.dataset.week;
    if (!week || !remote || !CFG.drops) return;
    let rows = [];
    try { const r = await api(`wire_drops?week=eq.${week}&select=who,kind,title,url,note&order=created_at.asc`); if (r.ok) rows = await r.json(); } catch { return; }
    for (const w of ["dad", "nick"]) {
      const pick = rows.filter(r => r.who === w && r.kind === "pick").pop(), box = document.querySelector(`[data-pick="${w}"]`);
      if (pick && box && safe(pick.url)) {
        const a = box.querySelector(".pick-link"); if (a.href !== pick.url) a.querySelector("img")?.remove();
        a.href = pick.url; a.querySelector("b").textContent = pick.title; box.querySelector(".pick-note").textContent = pick.note || "";
        box.hidden = false; document.getElementById("picks").classList.remove("empty"); if (w === "nick") document.getElementById("pick-open")?.remove();
      }
      const tape = document.querySelector(`[data-tape="${w}"]`), list = tape?.querySelector(".tracks"); if (!list) continue;
      const have = new Set([...list.querySelectorAll("a")].map(a => a.href));
      for (const t of rows.filter(r => r.who === w && r.kind === "track").slice(-3)) {
        const u = safe(t.url); if (!u || have.has(new URL(u).href)) continue;
        const li = document.createElement("li"), a = document.createElement("a"); a.href = u; a.target = "_blank"; a.rel = "noopener"; a.textContent = t.title; li.append(a);
        if (t.note) { const e = document.createElement("em"); e.textContent = t.note; li.append(e); }
        list.append(li); tape.classList.remove("blank"); tape.querySelector(".nothing")?.remove();
      }
    }
  }
  drops();
})();
