/* The drop form. Posts to one database function that checks the person's drop code on the server;
   the public key in the page can't write to the table by any other route. See supabase/drops.sql. */
(function () {
  const CFG = window.WIRE || {}, $ = s => document.querySelector(s), week = nextSunday(), msg = $(".drop-msg");
  // The Sunday this drop belongs to, on Pacific time. On a Sunday that's today, and it shows up straight away.
  function nextSunday() { const d = new Date(new Date().toLocaleString("en-US", { timeZone: "America/Los_Angeles" })); d.setDate(d.getDate() + (7 - d.getDay()) % 7); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, "0")}-${String(d.getDate()).padStart(2, "0")}`; }
  const mem = { get: k => { try { return JSON.parse(localStorage.getItem(k)); } catch { return null; } }, set: (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} } };
  let who = mem.get("wire-who"), kind = "pick";
  const say = (t, bad) => { msg.textContent = t; msg.style.color = bad ? "#ff8a7a" : "#7ee058"; };
  const paint = () => {
    document.querySelectorAll(".who").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.who === who)));
    document.querySelectorAll("[data-kind]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.kind === kind)));
    $("#d-codewrap").hidden = Boolean(who && mem.get(`wire-code-${who}`));
  };
  document.querySelectorAll(".who").forEach(b => { b.onclick = () => { who = b.dataset.who; mem.set("wire-who", who); paint(); }; });
  document.querySelectorAll("[data-kind]").forEach(b => { b.onclick = () => { kind = b.dataset.kind; paint(); }; });
  paint();

  // Paste a YouTube or Spotify link and the title fills itself in (Spotify allows this from a browser; noembed covers YouTube).
  $("#d-url").addEventListener("change", async e => {
    const u = e.target.value.trim(), t = $("#d-title"); if (t.value || !u) return;
    const api = /open\.spotify\.com/.test(u) ? "https://open.spotify.com/oembed?url=" : /youtu\.?be/.test(u) ? "https://noembed.com/embed?url=" : null; if (!api) return;
    try { const j = await (await fetch(api + encodeURIComponent(u))).json(); if (!t.value && j.title) t.value = j.title.slice(0, 120); } catch {}
  });

  $("#drop").onsubmit = async e => {
    e.preventDefault();
    const url = $("#d-url").value.trim(), title = $("#d-title").value.trim(), note = $("#d-note").value.trim(), code = $("#d-code").value || (who && mem.get(`wire-code-${who}`));
    if (!who) return say("Tap who you are first.", true);
    if (!/^https:\/\/\S+$/.test(url)) return say("The link has to start with https://", true);
    if (!title) return say("Give it a name so the other one knows what it is.", true);
    if (!code) { $("#d-codewrap").hidden = false; return say("Needs your drop code.", true); }
    if (!CFG.drops) return say("Dropping isn't switched on yet. (This is the preview, or the database step hasn't been done.)", true);
    say("Dropping…");
    let r, out = "";
    try {
      r = await fetch(`${CFG.supabaseUrl}/rest/v1/rpc/wire_drop`, { method: "POST", headers: { apikey: CFG.supabaseKey, "Content-Type": "application/json" }, body: JSON.stringify({ p_who: who, p_code: code, p_week: week, p_kind: kind, p_title: title, p_url: url, p_note: note }) });
      out = await r.json().catch(() => "");
    } catch { return say("No connection. Nothing was lost, try again.", true); }
    if (r.status === 404) return say("Dropping isn't switched on yet.", true);
    if (!r.ok) return say("That didn't save. Try again in a minute.", true);
    if (out === "bad code") { mem.set(`wire-code-${who}`, null); $("#d-code").value = ""; paint(); return say("Wrong drop code.", true); }
    if (out === "slow down") return say("Too many wrong codes. Try again in 15 minutes.", true);
    if (out !== "ok") return say(String(out || "That didn't save."), true);
    mem.set(`wire-code-${who}`, code); ["#d-url", "#d-title", "#d-note"].forEach(s => { $(s).value = ""; }); paint();
    say(kind === "pick" ? "Dropped. It leads the page on Sunday." : "On the tape for Sunday.");
  };
})();
