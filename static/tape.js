/* The tapes play. Tap a track (or the play button) and the official Spotify or YouTube player opens inside the cassette.
   Nothing is loaded from either until that tap, and the reels only turn while the player says there's sound.
   Spotify plays a 30-second preview unless that browser is signed in to Spotify. YouTube plays the whole song. */
(function () {
  const HOST = { spotify: "https://open.spotify.com", youtube: "https://www.youtube-nocookie.com" };
  function parse(href) {
    let u; try { u = new URL(href); } catch { return null; }
    const h = u.hostname.replace(/^(www|m|music)\./, ""), p = u.pathname;
    let m;
    if (h === "open.spotify.com" && (m = /^\/(?:intl-[\w-]+\/)?(track|album|playlist|episode)\/([A-Za-z0-9]{22})\/?$/.exec(p))) return { on: "spotify", name: "Spotify", src: `${HOST.spotify}/embed/${m[1]}/${m[2]}` };
    const id = h === "youtu.be" ? p.slice(1) : h === "youtube.com" ? (p === "/watch" ? u.searchParams.get("v") : (/^\/(?:shorts|embed|live)\/([^/]+)/.exec(p) || [])[1]) : null;
    return /^[\w-]{11}$/.test(id || "") ? { on: "youtube", name: "YouTube", src: `${HOST.youtube}/embed/${id}?autoplay=1&playsinline=1&enablejsapi=1&rel=0&origin=${encodeURIComponent(location.origin)}` } : null;
  }

  let now = null;                                            // the one tape that's playing: { box, a, frame, on, timer }
  function eject() {
    if (!now) return;
    clearTimeout(now.timer); now.deck.remove(); now.box.classList.remove("rolling"); now.a.removeAttribute("aria-current"); const b = now.box; now = null; label(b);
  }
  function label(box) {
    const btn = box.querySelector(".tape-play"), any = [...box.querySelectorAll(".tracks a")].some(a => parse(a.href)); if (!btn) return;
    const on = now?.box === box; btn.hidden = !any; btn.textContent = on ? "■\uFE0E" : "▶\uFE0E"; btn.setAttribute("aria-label", `${on ? "Stop" : "Play"} ${box.dataset.tape === "dad" ? "Dad" : "Nick"}'s tape`);
  }
  function play(a) {
    const t = parse(a.href), box = a.closest(".cassette"); eject();
    const deck = document.createElement("div"), frame = document.createElement("iframe"), out = document.createElement("a");
    deck.className = "deck"; frame.className = t.on; frame.title = `${t.name} player: ${a.textContent}`; frame.allow = "autoplay; encrypted-media; fullscreen"; frame.referrerPolicy = "strict-origin-when-cross-origin"; frame.src = t.src;
    out.href = a.href; out.target = "_blank"; out.rel = "noopener"; out.textContent = `Open in ${t.name}`;
    deck.append(frame, out); a.closest("li").append(deck); a.setAttribute("aria-current", "true");
    now = { box, a, deck, frame, on: t.on, timer: setTimeout(() => { out.textContent = `The player didn't load. Open it in ${t.name}`; frame.remove(); }, 8000) };
    if (t.on === "youtube") frame.onload = () => frame.contentWindow.postMessage(JSON.stringify({ event: "listening", id: 1, channel: "widget" }), HOST.youtube);
    label(box);
  }

  addEventListener("message", e => {
    if (!now || e.source !== now.frame.contentWindow || e.origin !== HOST[now.on]) return;
    clearTimeout(now.timer);
    let d = e.data; if (typeof d === "string") try { d = JSON.parse(d); } catch { return; }
    if (now.on === "spotify") {
      if (d?.type === "ready") now.frame.contentWindow.postMessage({ command: "play" }, HOST.spotify);
      if (d?.type === "playback_update") now.box.classList.toggle("rolling", d.payload?.isPaused === false);
    } else {
      const s = d?.event === "onStateChange" ? d.info : d?.info?.playerState;
      if (typeof s === "number") now.box.classList.toggle("rolling", s === 1);
    }
  });

  document.querySelectorAll(".cassette").forEach(box => {
    const b = document.createElement("button"); b.type = "button"; b.className = "tape-play"; box.querySelector(".reels").append(b);
    b.onclick = () => { if (now?.box === box) return eject(); const a = [...box.querySelectorAll(".tracks a")].find(a => parse(a.href)); if (a) play(a); };
    box.querySelector(".tracks").addEventListener("click", e => {
      const a = e.target.closest("a"); if (!a || a.closest(".deck") || e.ctrlKey || e.metaKey || e.shiftKey || !parse(a.href)) return;
      e.preventDefault(); if (now?.a === a) eject(); else play(a);
    });
    label(box); new MutationObserver(() => label(box)).observe(box.querySelector(".tracks"), { childList: true });   // app.js adds tracks later
  });
  window.WireTape = { parse };
})();
