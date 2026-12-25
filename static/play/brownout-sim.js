/* BROWNOUT physics. No DOM, no randomness, no clock: the same settings give the same run on both coasts.
   Two motors share one battery. Shoulder swings the crate up 90 degrees, wrist flips it 180 onto the shelf. */
(function (root) {
  const DT = 1 / 240, G = 9.81, LIMIT = 7;
  const MOTOR = { k: .1, r: .12 };                         // V per rad/s (and Nm per A), ohms
  const BATTERY = { v: 12.6, r: .045 };
  const GEAR = { min: 10, step: 4, n: 32 }, AMPS = { min: 8, step: 2, n: 32 };
  const ALPHABET = "0123456789ABCDEFGHJKMNPQRSTVWXYZ";      // Crockford: no I, L, O or U to mishear

  const CRATES = [
    { name: "Cast-iron stove", icon: "stove", kg: 17, off: .16, trip: 104, soft: null },
    { name: "Crate of eggs", icon: "eggs", kg: 6, off: .2, trip: 88, soft: 1.5 },
    { name: "Server rack", icon: "rack", kg: 12, off: .42, trip: 80, soft: 2.6 },
    { name: "Grand piano (small)", icon: "piano", kg: 21, off: .3, trip: 112, soft: 2.2 },
    { name: "Aquarium, occupied", icon: "tank", kg: 13, off: .22, trip: 96, soft: 1.45 },
    { name: "Bowling balls", icon: "balls", kg: 15, off: .36, trip: 96, soft: null },
    { name: "Mystery crate", icon: "mystery", kg: 14, off: .3, trip: 90, soft: 1.9 },
    { name: "Mystery crate", icon: "mystery", kg: 18, off: .24, trip: 100, soft: 1.6 },
  ];

  const HARD = ["stove", "balls", "eggs", "rack", "piano", "tank"];   // easiest first

  /* Four co-op crates and one duel crate, chosen by the issue date, so a rematch is never the same. */
  function lineup(date) {
    let s = [...String(date)].reduce((h, c) => (h * 33 + c.charCodeAt(0)) >>> 0, 5381);
    const rnd = () => (s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32;
    const mixed = CRATES.slice(0, 6).map(c => [rnd(), c]).sort((a, b) => a[0] - b[0]).map(p => p[1]), star = c => c.icon === "piano" || c.icon === "tank";
    const pool = [...mixed.filter(star), ...mixed.filter(c => !star(c)).slice(0, 2)]        // the piano and the aquarium always turn up
      .sort((a, b) => HARD.indexOf(a.icon) - HARD.indexOf(b.icon));
    const vary = c => ({ ...c, kg: Math.round(c.kg * (.92 + rnd() * .16)), trip: 2 * Math.round(c.trip * (.96 + rnd() * .08) / 2) });
    return [pool[0], pool[2], pool[1], pool[3], CRATES[6 + Math.floor(rnd() * 2)]].map(vary);
  }

  /* Safari and Chrome may round Math.cos differently in the last digit. Plain arithmetic is exact everywhere,
     so both phones get the same time. cos(x) = -sin(x - 90 degrees), good to 1e-9 over the arm's whole swing. */
  function cos(x) {
    const y = x - Math.PI / 2, q = y * y; let term = y, sum = y;
    for (let n = 1; n < 10; n++) { term *= -q / ((2 * n) * (2 * n + 1)); sum += term; }
    return -sum;
  }

  const settings = (g, a) => ({ gear: GEAR.min + GEAR.step * g, amps: AMPS.min + AMPS.step * a });
  const armKg = 4, gearKg = gear => .6 + gear * .025;       // a bigger wrist gearbox is dead weight for the shoulder
  const EFF = .82;
  const shoulderNeeds = (c, wristGear) => (c.kg + gearKg(wristGear)) * G + armKg * G / 2;
  const wristNeeds = c => c.kg * G * c.off;
  const strength = s => s.gear * s.amps * MOTOR.k * EFF;
  const topSpeed = s => BATTERY.v / MOTOR.k / s.gear;

  function run(crate, sh, wr) {
    const J1 = c => (c.kg + gearKg(wr.gear)) + armKg / 3 + sh.gear ** 2 * .0004, J2 = c => c.kg * (c.off ** 2 + .05) + wr.gear ** 2 * .0002;
    const a = { x: 0, v: 0, end: Math.PI / 2, done: null, hit: 0 }, b = { x: 0, v: 0, end: Math.PI, done: null, hit: 0 };
    let t = 0, still = 0, out = 0, trips = 0, fail = null, maxA = 0; const frames = [];
    const current = (j, s, volts) => j.done !== null ? 0 :
      Math.max(-s.amps, Math.min(s.amps, (volts - MOTOR.k * j.v * s.gear) / MOTOR.r));   // negative = the motor is braking
    let v = BATTERY.v;
    for (let i = 0; t < LIMIT; i++, t += DT) {
      let i1 = 0, i2 = 0;
      if (out > 0) out -= DT;
      else {
        i1 = current(a, sh, v); i2 = current(b, wr, v);
        if (Math.max(0, i1) + Math.max(0, i2) > crate.trip) { out = 1; trips++; i1 = i2 = 0; if (trips === 3) { fail = "brownout"; } }
      }
      maxA = Math.max(maxA, i1 + i2);
      v += ((out > 0 ? 5.5 : BATTERY.v - BATTERY.r * Math.max(0, i1 + i2)) - v) * .3;
      const step = (j, torque, load, J, gear) => {
        if (j.done !== null) return;
        const drag = 2 + gear * .05;                       // friction, always against the motion
        let net = torque - load; net = Math.abs(j.v) < .01 && Math.abs(net) < drag ? 0 : net - Math.sign(j.v || net) * drag;
        j.v += net / J * DT; j.x += j.v * DT;
        if (j.x <= 0) { j.x = 0; j.v = Math.max(0, j.v); }
        if (j.x >= j.end) { j.hit = j.v; j.x = j.end; j.v = 0; j.done = t; if (crate.soft && j.hit > crate.soft) fail = "smash"; }
      };
      step(a, i1 * MOTOR.k * sh.gear * EFF, shoulderNeeds(crate, wr.gear) * cos(a.x), J1(crate), sh.gear);
      step(b, i2 * MOTOR.k * wr.gear * EFF, wristNeeds(crate) * cos(b.x), J2(crate), wr.gear);
      if (i % 4 === 0) frames.push([a.x, b.x, v, i1, i2, out > 0 ? 1 : 0]);
      still = out <= 0 && [a, b].every(j => j.done !== null || Math.abs(j.v) < .02) ? still + DT : 0;
      if (still > .8) fail = "stall";                      // nothing's moving and nothing's going to
      if (fail || (a.done !== null && b.done !== null)) break;
    }
    if (!fail && t >= LIMIT) fail = "stall";
    frames.push([a.x, b.x, v, 0, 0, fail === "brownout" ? 1 : 0]);
    return { ok: !fail, fail, time: Math.round(t * 100) / 100, trips, maxA: Math.round(maxA), hits: [a.hit, b.hit], done: [a.done, b.done], frames, fps: 60 };
  }

  /* "S7K4" = Shoulder, gear 7, amps K, check digit. The check digit knows the crate and the week, so a stale or misheard code is caught. */
  const check = (role, g, a, crateNo) => ALPHABET[(role === "S" ? 11 : 23) * 1 + g * 3 + a * 7 + crateNo * 5 & 31];
  const encode = (role, g, a, crateNo) => role + ALPHABET[g] + ALPHABET[a] + check(role, g, a, crateNo);
  function decode(text, role, crateNo) {
    const s = String(text).toUpperCase().replace(/[^0-9A-Z]/g, "").replace(/(?!^)O/g, "0").replace(/[IL]/g, "1").replace(/U/g, "V");
    if (s.length !== 4) return { error: "Codes are 4 characters." };
    if (s[0] !== role) return { error: role === "S" ? "That's a wrist code. You need the shoulder code (starts with S)." : "That's a shoulder code. You need the wrist code (starts with W)." };
    const g = ALPHABET.indexOf(s[1]), a = ALPHABET.indexOf(s[2]);
    if (g < 0 || a < 0 || s[3] !== check(role, g, a, crateNo)) return { error: "Doesn't check out. Misheard, or from another crate or another week?" };
    return { g, a };
  }
  /* Good-not-perfect answer to compare against: a few hill climbs, about a quarter of a second. */
  function solve(crate) {
    let best = null;
    const cost = p => { const r = run(crate, settings(p[0], p[1]), settings(p[2], p[3])); return r.ok ? r.time : 99; };
    for (const start of [[12, 26, 6, 14], [24, 18, 14, 18], [29, 12, 22, 14], [28, 20, 28, 10]]) {
      let p = start, c = cost(p);
      for (const d of [4, 2, 1, 1]) for (let i = 0; i < 4; i++) for (const s of [d, -d]) {
        const q = p.slice(); q[i] = Math.max(0, Math.min(31, q[i] + s)); const cq = cost(q); if (cq < c) { p = q; c = cq; }
      }
      if (!best || c < best.time) best = { time: c, p };
    }
    return best;
  }
  const api = { solve, run, lineup, settings, encode, decode, strength, topSpeed, shoulderNeeds, wristNeeds, GEAR, AMPS, MOTOR, CRATES };
  if (typeof module !== "undefined" && module.exports) module.exports = api; else root.Brownout = api;
})(typeof window !== "undefined" ? window : globalThis);
