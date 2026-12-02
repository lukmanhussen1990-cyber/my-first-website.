/* Film engine + timeline for "Mujhe bhi ghar chhod doge?"
   renderFrame(t) draws one 1080x1920 frame: painted background (GPT image),
   code-built characters on top, lights, grain, vignette and captions. */
(function () {
  'use strict';
  const W = 1080, H = 1920, FPS = 30, END = 54.0, BLACK_AT = 53.55;
  const C = window.CHAR, ENV = window.VO_ENV.env, BG = window.BG;
  const f = (n) => Math.round(n * 10) / 10;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const E = {
    lin: (t) => t,
    inOut: (t) => (t < 0.5 ? 2 * t * t : 1 - Math.pow(-2 * t + 2, 2) / 2),
    out: (t) => 1 - Math.pow(1 - t, 3),
    in: (t) => t * t * t,
  };
  const tw = (lt, t0, t1, a, b, e = 'inOut') => a + (b - a) * E[e](clamp((lt - t0) / ((t1 - t0) || 1e-6), 0, 1));
  const amp = (t) => ENV[clamp(Math.floor(t * FPS), 0, ENV.length - 1)] || 0;
  const ampS = (t) => (amp(t - 1 / 30) + amp(t) * 2 + amp(t + 1 / 30)) / 4;
  const blink = (t, seed = 0) => {
    const per = 2.9 + (seed % 4) * 0.55, ph = (t + seed * 1.37) % per;
    if (ph < 0.07) return 1 - ph / 0.07;
    if (ph < 0.14) return (ph - 0.07) / 0.07;
    return 1;
  };
  const place = (svg, x, y, s = 1, r = 0) => `<g transform="translate(${f(x)},${f(y)}) rotate(${f(r)}) scale(${s})">${svg}</g>`;
  const noise = (t, k = 1) => Math.sin(t * 13.1 * k) * 0.5 + Math.sin(t * 7.3 * k + 1.7) * 0.3 + Math.sin(t * 23.7 * k + 4.1) * 0.2;

  /* ---------- layout anchors per background (tuned to the real images) ---------- */
  const LAY = window.LAY = {
    b01: { vicky: { x: 790, y: 845, s: 1.72 }, door: { x: 118, y: 1018 }, me: { x: 290, y: 845, s: 1.72 }, grade: { k: 0.36, b: 0.78 } },
    b02: { pooja: { x: 525, y: 805, s: 1.32 }, grade: { k: 0.4, b: 0.74 } },
    b03: { mirror: { x: 552, y: 360, w: 536, h: 152, rx: 44, srcY: 440, frame: false }, road: { x: 580, y: 900 }, wheel: { x: 1110, y: 1430, s: 1.25 }, grade: { k: 0.35, b: 0.8 } },
    b05: { tray: { x: 735, y: 980, s: 1.25, r: -6 }, port: { x: 520, y: 712 }, grade: { k: 0.3, b: 0.82 } },
    b04: { car: { x: 551, y: 1423 }, moon: { x: 844, y: 241 } },
    b06: { car: { x: 560, y: 1150 }, lights: [[385, 1110], [640, 1120]], gap: { x: 228, y: 900, s: 0.2 }, start: { x: 330, y: 1146, s: 0.3 }, grade: { k: 0.3, b: 0.8 } },
    b07: { stand: { x: 600, y: 862, s: 0.5 }, grade: { k: 0.16, b: 0.98 } },
    b08: { real: { x: 330, y: 1414, s: 0.42 }, fake: { x: 600, y: 1106, s: 0.24 } },
    b09: { door: { x: 430, y: 700, s: 1.2 }, clip: 'M250,318 L566,318 L604,470 L644,1244 L298,1244 L252,900 Z', grade: { k: 0.32, b: 0.9, tint: [1.0, 0.8, 0.55] } },
  };

  /* ---------- captions ---------- */
  const SEG = [
    [0.00, 0.70, [['VICKY...', 'y']]],
    [1.00, 3.25, [['MUJHE JUNGLE ME', 'y'], ['CHHOD KE KYUN', 'y'], ['CHALE GAYE?', 'y']]],
    [3.95, 5.54, [['PHONE PE POOJA', 'w'], ['RO RAHI THI...', 'w']]],
    [6.20, 6.92, [['JABKI POOJA', 'w']]],
    [7.15, 7.98, [['PEECHE HI BAITHI THI', 'y']]],
    [8.90, 9.99, [['RAAT KE 12 BAJE', 'w']]],
    [10.48, 13.78, [['MAIN VICKY AUR', 'w'], ['USKI BANDI POOJA KO', 'w'], ['PARTY SE GHAR', 'w'], ['CHHOD RAHA THA', 'w']]],
    [14.48, 18.03, [['RASTE ME POOJA', 'w'], ['APNA PHONE', 'w'], ['CHARGING PE LAGA KE', 'w'], ['JUNGLE KI TARAF GAYI...', 'w']]],
    [18.68, 19.26, [['AUR LAUTI...', 'w']]],
    [19.66, 20.89, [['TOH EKDUM CHUP THI', 'y']]],
    [21.63, 22.82, [['PHONE PE POOJA CHEEKHI', 'w']]],
    [23.26, 24.30, [['USE GAADI SE UTAARO!', 'y']]],
    [24.95, 26.24, [['PEECHE WALI', 'w'], ['DHEERE SE BOLI', 'w']]],
    [26.84, 27.61, [['GAADI MAT ROKNA', 'y']]],
    [28.33, 29.60, [['HUMNE GAADI', 'w'], ['WAPAS MOD DI', 'w']]],
    [30.26, 32.13, [['HEADLIGHT ME POOJA', 'w'], ['SADAK PE KHADI THI...', 'w']]],
    [32.66, 33.54, [['HAATH HILA RAHI THI', 'w']]],
    [34.40, 35.51, [['VICKY NE DARWAZA KHOLA...', 'w']]],
    [36.08, 37.64, [['TABHI MERI NAZAR', 'w'], ['CHARGING PE PADI', 'w']]],
    [38.35, 40.00, [['POOJA KA PHONE', 'y'], ['TOH GAADI ME HI THA', 'y']]],
    [40.63, 41.85, [['TOH CALL KAUN', 'y'], ['KAR RAHA THA?', 'y']]],
    [42.72, 44.52, [['PEECHE WALI POOJA', 'w'], ['KAANPTE HUE BOLI', 'w']]],
    [45.08, 46.47, [['MAINE USE', 'y'], ['JUNGLE ME DEKHA THA...', 'y']]],
    [47.14, 48.50, [['WO MERI AWAAZ ME', 'y'], ['BULATI HAI', 'y']]],
    [49.23, 50.24, [['BAHAR WALI JHUKI...', 'w']]],
    [50.61, 51.25, [['AUR MUSKURAYI', 'w']]],
    [51.89, 53.11, [['MUJHE BHI', 'y'], ['GHAR CHHOD DOGE?', 'y']]],
  ];
  const CAPS = [];
  SEG.forEach(([a, b, chunks]) => {
    const n = chunks.map(([s]) => s.replace(/[^A-Z0-9]/g, '').length);
    const tot = n.reduce((x, y) => x + y, 0);
    let acc = 0;
    chunks.forEach(([s, col], i) => {
      CAPS.push({ t: a + (b - a) * (acc / tot) - 0.04, text: s, col, segEnd: b });
      acc += n[i];
    });
  });
  CAPS.forEach((c, i) => {
    const next = CAPS[i + 1];
    c.end = next ? Math.min(next.t, c.segEnd + 1.0) : BLACK_AT;
  });
  window.CAPS = CAPS;

  /* ---------- reusable drawing helpers ---------- */
  function vickyPhone(T, lt, e = {}, ph = {}) {
    const L = LAY.b01.vicky;
    const head = Object.assign({ open: blink(T, 1), mouth: 'o', mo: 0.4, brow: 'worried', lookX: 0.45, lookY: 0.4, glow: 0.1 }, e);
    const fig = C.figure('vicky', { pose: 'phone', head, phone: Object.assign({ screen: 'callActive', wave: ampS(T), t: T, time: clock(T) }, ph) });
    return place(fig, L.x, L.y, L.s);
  }
  function clock(T) { const s = Math.floor(7 + T); return `00:${String(s).padStart(2, '0')}`; }
  function phoneCloseUp(T, lt, o = {}) {
    // Vicky's hand holding the phone close to camera
    const x = o.x || 560, y = o.y || 900, s = o.s || 2.6, r = o.r || -5;
    const pv = C.PAL.vicky;
    const ph = C.phone(Object.assign({ screen: 'callActive', wave: clamp(ampS(T) * (o.waveMul || 1.15), 0, 1), t: T, time: clock(T) }, o.phone || {}));
    const handBack = C.hand(pv, { x: -70, y: 210, rot: 20, scale: 1.3, pose: 'grip', flip: true, bracelet: 'steel' });
    const thumb = `<line x1="-62" y1="120" x2="-40" y2="70" stroke="${C.OUT}" stroke-width="27" stroke-linecap="round"/><line x1="-62" y1="120" x2="-40" y2="70" stroke="${pv.skin}" stroke-width="21" stroke-linecap="round"/>`;
    const fingers = [0, 1, 2].map((i) => `<line x1="78" y1="${40 + i * 38}" x2="92" y2="${46 + i * 38}" stroke="${C.OUT}" stroke-width="27" stroke-linecap="round"/><line x1="78" y1="${40 + i * 38}" x2="92" y2="${46 + i * 38}" stroke="${pv.skin}" stroke-width="21" stroke-linecap="round"/>`).join('');
    const sleeve = `<path d="M-150,250 C-110,236 -20,236 10,262 L-120,820 L-420,820 Z" fill="${pv.jacket}" stroke="${C.OUT}" stroke-width="4" stroke-linejoin="round"/>` +
      `<path d="M-150,250 C-110,236 -20,236 10,262 L-6,300 C-40,276 -120,278 -160,292 Z" fill="${pv.jacketLo}" stroke="${C.OUT}" stroke-width="3"/>`;
    return place(sleeve + handBack + fingers + ph + thumb, x, y, s, r);
  }
  function poojaSeat(T, e = {}, o = {}) {
    const L = LAY.b02.pooja;
    const head = Object.assign({ open: blink(T, 2) }, e);
    const fig = C.figure(o.name || 'pooja', { pose: o.pose || 'sit', t: T, tilt: o.tilt || 0, head });
    const shadow = `<ellipse cx="${f(L.x + 30)}" cy="${f(L.y + 170 * L.s)}" rx="${f(220 * L.s)}" ry="${f(330 * L.s)}" fill="#000" opacity=".45" filter="url(#soft)"/>`;
    return shadow + place(fig, L.x + (o.dx || 0), L.y + (o.dy || 0), L.s * (o.sm || 1));
  }
  function mirrorView(T, inner) {
    const m = LAY.b03.mirror, id = C.uid('mir');
    const x0 = m.x - m.w / 2, y0 = m.y - m.h / 2, k = m.w / W;
    const rx = m.rx || m.h * 0.3;
    let s = m.frame === false ? '' : `<rect x="${x0 - 16}" y="${y0 - 16}" width="${m.w + 32}" height="${m.h + 32}" rx="${m.h * 0.34}" fill="#0b0d10" stroke="#000" stroke-width="5"/>` +
      `<rect x="${m.x - 18}" y="${y0 - 70}" width="36" height="58" fill="#0b0d10" stroke="#000" stroke-width="4"/>`;
    s += `<clipPath id="${id}"><rect x="${x0}" y="${y0}" width="${m.w}" height="${m.h}" rx="${rx}"/></clipPath>`;
    s += `<g clip-path="url(#${id})"><g transform="translate(${m.x},0) scale(-1,1) translate(${-m.x},0)">`;
    s += `<g transform="translate(${x0},${y0 - (m.srcY || 930) * k}) scale(${k})" filter="url(#mirdim)"><image href="${BG.b02}" x="0" y="0" width="${W}" height="${H}" preserveAspectRatio="xMidYMid slice"/>${inner}</g>`;
    s += `</g><rect x="${x0}" y="${y0}" width="${m.w}" height="${m.h}" fill="#06141a" opacity=".2"/>`;
    s += `<path d="M${x0},${y0 + m.h * 0.9} L${x0 + m.w * 0.35},${y0} L${x0 + m.w * 0.5},${y0} L${x0 + m.w * 0.12},${y0 + m.h} Z" fill="#fff" opacity=".07"/></g>`;
    return s;
  }
  function poojaInBackSeat(T, e) { // pooja drawn in b02 coordinates (used inside mirror)
    const L = LAY.b02.pooja;
    return place(C.figure('pooja', { pose: 'sit', head: e }), L.x, L.y, L.s);
  }

  function cableTo(cx, cy) {
    const P0 = LAY.b05.port;
    return `<path d="M${P0.x},${P0.y + 30} C${P0.x},${P0.y + 190} ${P0.x - 80},${P0.y + 390} ${P0.x + 40},${P0.y + 450} C${P0.x + 120},${P0.y + 490} ${f(cx - 20)},${f(cy + 34)} ${f(cx)},${f(cy)}" stroke="${C.OUT}" stroke-width="17" fill="none" stroke-linecap="round"/>` +
      `<path d="M${P0.x},${P0.y + 30} C${P0.x},${P0.y + 190} ${P0.x - 80},${P0.y + 390} ${P0.x + 40},${P0.y + 450} C${P0.x + 120},${P0.y + 490} ${f(cx - 20)},${f(cy + 34)} ${f(cx)},${f(cy)}" stroke="#d9d6cf" stroke-width="10" fill="none" stroke-linecap="round"/>` +
      `<rect x="${P0.x - 34}" y="${P0.y - 18}" width="68" height="52" rx="8" fill="#e4e1da" stroke="${C.OUT}" stroke-width="4"/><rect x="${P0.x - 18}" y="${P0.y + 30}" width="36" height="16" rx="4" fill="#cfccc4" stroke="${C.OUT}" stroke-width="3"/>`;
  }
  function trayPhone(o, dx = 0, dy = 0) {
    const L = LAY.b05.tray, r = L.r * Math.PI / 180, bx = -Math.sin(r) * 163 * L.s, by = Math.cos(r) * 163 * L.s;
    const x = L.x + dx, y = L.y + dy;
    return cableTo(x + bx, y + by) + place(C.phoneCharging(Object.assign({ cable: false }, o)), x, y, L.s, L.r) +
      `<rect x="${f(x + bx - 16)}" y="${f(y + by - 6)}" width="32" height="26" rx="5" fill="#e4e1da" stroke="${C.OUT}" stroke-width="3" transform="rotate(${L.r},${f(x + bx)},${f(y + by)})"/>`;
  }

  /* ---------- lights (HTML overlays) ---------- */
  const glow = (x, y, r, col, a, blend = 'screen') =>
    `<div style="position:absolute;inset:0;background:radial-gradient(circle at ${x}px ${y}px, ${col} 0, rgba(0,0,0,0) ${r}px);opacity:${f(a * 100) / 100};mix-blend-mode:${blend}"></div>`;
  const flash = (col, a) => a > 0.005 ? `<div style="position:absolute;inset:0;background:${col};opacity:${a.toFixed(3)}"></div>` : '';
  const hazard = (T) => {
    const ph = (T * 1.35) % 1, on = ph < 0.45 ? 1 : 0.06;
    const Ls = LAY.b06.lights;
    return glow((Ls[0][0] + Ls[1][0]) / 2, Ls[0][1] + 40, 650, 'rgba(255,150,40,.4)', on) +
      Ls.map(([x, y]) => glow(x, y, 140, 'rgba(255,200,110,.75)', on)).join('');
  };

  /* ---------- the shots ---------- */
  // each: [t0, t1, bg, opts]; opts: cam:{s:[a,b], x:[a,b], y:[a,b], ox, oy, e}, flip, blur, dim, draw(T,lt,d), light(T,lt,d), shake(T,lt), grade
  const S = [];
  const shot = (t0, t1, bg, o) => S.push(Object.assign({ t0, t1, bg }, o));

  // 1. "Vicky..." — phone close-up (call on speaker)
  shot(0, 0.95, 'b01', {
    blur: 14, dim: 0.7, cam: { s: [1.06, 1.1] },
    draw: (T, lt) => phoneCloseUp(T, lt),
    light: (T) => glow(560, 900, 520, 'rgba(120,220,255,.35)', 0.9),
    flashIn: 0.25,
  });
  // 2. "mujhe jungle me chhod ke kyun chale gaye?" — Vicky shocked, on speaker
  shot(0.95, 3.7, 'b01', {
    cam: { s: [1.04, 1.12], x: [-20, -60], y: [0, -20] },
    draw: (T, lt) => vickyPhone(T, lt, { mouth: 'o', mo: 0.3 + 0.1 * Math.sin(T * 3) }),
    light: () => glow(470, 1050, 420, 'rgba(120,220,255,.28)', 1),
  });
  // 3. "Phone pe Pooja ro rahi thi..." — the call screen
  shot(3.7, 6.05, 'b01', {
    blur: 16, dim: 0.65, cam: { s: [1.0, 1.14] },
    draw: (T, lt) => phoneCloseUp(T, lt, { y: 940, s: 2.8 }),
    light: () => glow(560, 940, 560, 'rgba(120,220,255,.35)', 0.9),
  });
  // 4. "jabki Pooja" — rear-view mirror shows her in the back seat
  shot(6.05, 7.05, 'b03', {
    cam: { s: [1.05, 1.55], ox: LAY.b03.mirror.x, oy: LAY.b03.mirror.y, e: 'out' },
    draw: (T) => mirrorView(T, poojaInBackSeat(T, { hairOver: 0.65, pitch: 0.55, open: 1, lookY: 0.5 })),
  });
  // 5. "peeche hi baithi thi." — Pooja in the back, silent, hair over face
  shot(7.05, 8.75, 'b02', {
    cam: { s: [1.02, 1.12], y: [0, -20] },
    draw: (T, lt) => poojaSeat(T, { hairOver: 0.55, pitch: 0.5, open: 1, lookY: 0.45, lookX: 0.1 }),
  });
  // 6. "Raat ke 12 baje," — highway establishing (flashback starts)
  shot(8.75, 10.35, 'b04', {
    cam: { s: [1.32, 1.06], ox: LAY.b04.car.x, oy: LAY.b04.car.y - 120, e: 'out' }, flashIn: 0.5,
    light: (T) => glow(LAY.b04.moon.x, LAY.b04.moon.y, 300, 'rgba(200,230,255,.35)', 0.8 + 0.2 * Math.sin(T * 2)) + glow(LAY.b04.car.x, LAY.b04.car.y - 140, 220, 'rgba(255,235,170,.35)', 0.7 + 0.3 * Math.abs(Math.sin(T * 7))),
  });
  // 7. "main..." — me, driving and smiling
  shot(10.35, 11.25, 'b01', {
    flip: true, cam: { s: [1.06, 1.12], x: [30, 50] },
    draw: (T) => place(C.figure('me', { pose: 'sit', head: { open: blink(T, 3), mouth: 'smile', lookX: -0.25 } }), LAY.b01.me.x, LAY.b01.me.y, LAY.b01.me.s),
  });
  // 8. "Vicky aur" — Vicky laughing
  shot(11.25, 12.35, 'b01', {
    cam: { s: [1.06, 1.1], x: [-30, -50] },
    draw: (T) => place(C.figure('vicky', { pose: 'sit', tilt: Math.sin(T * 9) * 2, head: { open: blink(T, 1), mouth: 'laugh', lookX: 0.4 } }), LAY.b01.vicky.x, LAY.b01.vicky.y + Math.abs(Math.sin(T * 9)) * -6, LAY.b01.vicky.s),
  });
  // 9. "uski bandi Pooja ko party se ghar chhod raha tha" — Pooja happy
  shot(12.35, 14.35, 'b02', {
    cam: { s: [1.02, 1.1] },
    draw: (T) => poojaSeat(T, { mouth: T < 13.4 ? 'laugh' : 'smile', lookX: Math.sin(T * 1.5) * 0.3 }, { tilt: Math.sin(T * 2.4) * 4 }),
  });
  // 10. "Raste me Pooja apna phone charging pe laga ke" — THE CLUE
  shot(14.35, 16.25, 'b05', {
    cam: { s: [1.0, 1.1], e: 'out' },
    draw: (T, lt) => {
      const L = LAY.b05.tray;
      const k = tw(lt, 0, 0.75, 0, 1, 'out');
      const dy = lerp(1050, 0, k), dx = lerp(-60, 0, k);
      const lit = lt < 0.7 ? 0 : (lt < 1.45 ? 1 : tw(lt, 1.45, 1.8, 1, 0));
      const ph = trayPhone({ screen: lit > 0.02 ? 'lock' : 'off', lit }, dx, dy);
      const hk = tw(lt, 1.0, 1.6, 0, 1, 'in');
      const hand = C.hand(C.PAL.pooja, { x: L.x + dx + 40, y: L.y + dy + 330 + hk * 700, rot: 8, scale: 2.0, pose: 'grip', bracelet: 'gold' });
      return ph + (hk < 1 ? hand : '');
    },
    light: (T, lt) => lt > 0.7 && lt < 1.8 ? glow(LAY.b05.tray.x, LAY.b05.tray.y, 420, 'rgba(160,220,255,.32)', 1) : '',
  });
  // 11. "jungle ki taraf gayi..." — car parked, she walks into the dark
  shot(16.25, 18.45, 'b06', {
    cam: { s: [1.0, 1.08] },
    draw: (T, lt, d) => {
      const A = LAY.b06.start, B = LAY.b06.gap, k = clamp(lt / d, 0, 1);
      const x = lerp(A.x, B.x, k), y = lerp(A.y, B.y, k), s = lerp(A.s, B.s, k);
      const op = tw(lt, d * 0.62, d, 1, 0);
      return `<g opacity="${f(op * 100) / 100}">${place(C.figure('pooja', { pose: 'walkBack', t: T }), x, y, s)}</g>`;
    },
    light: (T) => hazard(T),
  });
  // 12. "aur lauti..." — she comes back out of the jungle, head down
  shot(18.45, 19.55, 'b06', {
    cam: { s: [1.06, 1.12] },
    draw: (T, lt, d) => {
      const A = LAY.b06.gap, B = LAY.b06.start, k = clamp(lt / (d + 1.2), 0, 1);
      const op = tw(lt, 0, 0.45, 0, 1);
      return `<g opacity="${f(op * 100) / 100}">${place(C.figure('pooja', { pose: 'walk', t: T * 0.7, head: { hairOver: 0.75, pitch: 0.7, lookY: 0.6, open: 1 } }), lerp(A.x, B.x, k), lerp(A.y, B.y, k), lerp(A.s, B.s, k))}</g>`;
    },
    light: (T) => hazard(T),
  });
  // 13. "toh ekdum chup thi." — silent, staring, never blinks
  shot(19.55, 21.45, 'b02', {
    cam: { s: [1.05, 1.2], y: [0, -40] },
    draw: (T) => poojaSeat(T, { hairOver: 0.55, pitch: 0.45, open: 1, lookY: 0.35, lookX: -0.15 }),
  });
  // 14. "Phone pe Pooja cheekhi," — the call screams
  shot(21.45, 23.15, 'b01', {
    blur: 16, dim: 0.6, cam: { s: [1.12, 1.18] },
    shake: (T, lt) => 7 * ampS(T),
    draw: (T, lt) => phoneCloseUp(T, lt, { waveMul: 1.6 }),
    light: () => glow(560, 900, 560, 'rgba(255,90,90,.25)', 1),
    flashIn: 0.35, flashCol: '#ff2a2a',
  });
  // 15. "Use gaadi se utaaro!" — Vicky panics, looks back at her
  shot(23.15, 24.85, 'b01', {
    cam: { s: [1.1, 1.2], x: [-50, -100] },
    shake: (T) => 6 * ampS(T),
    draw: (T, lt) => vickyPhone(T, lt, { mouth: 'scream', mo: 0.35 + 0.4 * ampS(T), brow: 'worried', lookX: -0.85, lookY: -0.1, open: 1 }),
    light: () => glow(470, 1050, 420, 'rgba(120,220,255,.28)', 1),
  });
  // 16. "Peeche wali dheere se boli," — she slowly lifts her head
  shot(24.85, 26.7, 'b02', {
    cam: { s: [1.05, 1.24], y: [0, -60] },
    draw: (T, lt, d) => {
      const k = tw(lt, 0.2, d, 0, 1);
      return poojaSeat(T, { hairOver: lerp(0.6, 0.32, k), pitch: lerp(0.6, 0, k), open: 1, lookY: lerp(0.5, -0.05, k), lookX: 0 });
    },
  });
  // 17. "Gaadi mat rokna." — extreme close-up whisper
  shot(26.7, 28.2, 'b02', {
    cam: { s: [2.0, 2.14], ox: LAY.b02.pooja.x, oy: LAY.b02.pooja.y - 205 },
    draw: (T) => poojaSeat(T, { hairOver: 0.3, pitch: 0, open: 1, lookY: -0.05, mouth: 'whisper', mo: ampS(T) * 1.3, brow: 'worried' }),
    grade: { bright: 0.9 },
  });
  // 18. "Humne gaadi wapas mod di." — U-turn
  shot(28.2, 30.1, 'b03', {
    blur: 2, cam: { s: [1.3, 1.3], x: [0, 60], e: 'inOut' }, bgShift: (T, lt) => [tw(lt, 0, 1.6, 0, -150), 0], bgRot: (T, lt) => tw(lt, 0, 1.6, 0, -3),
    shake: () => 5,
    draw: (T, lt) => { const L = LAY.b03.wheel; return place(C.wheel(tw(lt, 0.05, 1.3, 0, -170, 'inOut')), L.x, L.y, L.s); },
    light: (T, lt) => `<div style="position:absolute;inset:0;background:linear-gradient(100deg, rgba(0,0,0,0) ${f(10 + lt * 50)}%, rgba(255,240,200,.25) ${f(20 + lt * 50)}%, rgba(0,0,0,0) ${f(34 + lt * 50)}%);mix-blend-mode:screen"></div>`,
  });
  // 19. "Headlight me Pooja sadak pe khadi thi..." — she's standing at the roadside
  shot(30.1, 32.55, 'b07', {
    cam: { s: [1.0, 1.1] }, flashIn: 0.3, flashCol: '#fff6dd',
    draw: (T) => { const L = LAY.b07.stand; return place(C.figure('pooja', { pose: 'stand', head: { open: blink(T, 5), mouth: 'frown', brow: 'sad', kajal: 0.8, lookY: -0.1 } }), L.x, L.y, L.s); },
  });
  // 20. "haath hila rahi thi." — waving for help
  shot(32.55, 34.3, 'b07', {
    cam: { s: [1.25, 1.38], oy: 1000 },
    draw: (T) => { const L = LAY.b07.stand; return place(C.figure('pooja', { pose: 'wave', t: T, head: { open: blink(T, 5), mouth: 'talk', mo: 0.35 + 0.3 * Math.abs(Math.sin(T * 7)), brow: 'sad', kajal: 0.9 } }), L.x, L.y, L.s); },
  });
  // 21. "Vicky ne darwaza khola..." — his hand on the handle, dome light comes on
  shot(34.3, 35.95, 'b01', {
    cam: { s: [1.85, 1.95], ox: 540, oy: LAY.b01.door.y, x: [455, 505] },
    draw: (T, lt) => {
      const D = LAY.b01.door, k = tw(lt, 0.1, 0.7, 0, 1, 'out'), pull = tw(lt, 0.8, 1.1, 0, 1, 'out');
      return C.hand(C.PAL.vicky, { x: D.x + 260 - k * 200 + pull * 26, y: D.y + 120 - k * 60, rot: -70 - pull * 10, scale: 1.25, pose: k > 0.9 ? 'grip' : 'relaxed', bracelet: 'steel' });
    },
    light: (T, lt) => glow(540, 120, 1200, 'rgba(255,196,110,.42)', tw(lt, 0.95, 1.25, 0, 1)),
  });
  // 22. "tabhi meri nazar" — my eyes drop to the console
  shot(35.95, 36.95, 'b01', {
    flip: true, cam: { s: [2.05, 2.15], ox: LAY.b01.me.x, oy: LAY.b01.me.y - 285, x: [250, 250] },
    draw: (T, lt) => place(C.figure('me', { pose: 'sit', head: { open: 1, brow: 'worried', lookX: tw(lt, 0.1, 0.4, 0, -0.35), lookY: tw(lt, 0.1, 0.4, 0, 0.85) } }), LAY.b01.me.x, LAY.b01.me.y, LAY.b01.me.s),
    light: () => glow(540, 120, 1200, 'rgba(255,196,110,.3)', 1),
  });
  // 23. "charging pe padi" — her phone, dark, on charge
  shot(36.95, 38.25, 'b05', {
    cam: { s: [1.08, 1.2] },
    draw: () => trayPhone({ screen: 'off' }),
  });
  // 24. "Pooja ka phone toh gaadi me hi tha." — it lights up: charging, no call
  shot(38.25, 40.5, 'b05', {
    cam: { s: [1.2, 1.42], ox: LAY.b05.tray.x, oy: LAY.b05.tray.y }, flashIn: 0.0,
    draw: (T, lt) => trayPhone({ screen: 'lock', lit: tw(lt, 0.15, 0.35, 0, 1) }),
    light: (T, lt) => glow(LAY.b05.tray.x, LAY.b05.tray.y, 520, 'rgba(160,220,255,.35)', tw(lt, 0.15, 0.35, 0, 1)),
    hit: 40.02,
  });
  // 25. "Toh call kaun kar raha tha?" — the caller photo starts grinning
  shot(40.5, 42.6, 'b01', {
    blur: 16, dim: 0.55, cam: { s: [1.08, 1.26] },
    shake: (T, lt) => (Math.sin(T * 50) > 0.7 ? 6 : 0),
    draw: (T, lt) => phoneCloseUp(T, lt, { waveMul: 0.4, phone: { creepyAvatar: tw(lt, 0.3, 1.6, 0, 1) } }),
    light: () => glow(560, 900, 560, 'rgba(120,220,255,.3)', 0.9),
  });
  // 26. "Peeche wali Pooja kaanpte hue boli," — the real Pooja, terrified
  shot(42.6, 44.95, 'b02', {
    cam: { s: [1.05, 1.16] },
    draw: (T) => poojaSeat(T, { open: blink(T, 2), mouth: 'frown', brow: 'worried', tears: 1, lookX: -0.2 }, { pose: 'hug', dx: Math.sin(T * 41) * 2 }),
  });
  // 27. "Maine use jungle me dekha tha..." — flashback in the jungle
  shot(44.95, 46.85, 'b08', {
    cam: { s: [1.0, 1.12], oy: 1200 }, flashIn: 0.4, grade: { sat: 0.6, bright: 0.85 },
    draw: (T, lt) => {
      const R = LAY.b08.real, F = LAY.b08.fake;
      const fk = place(C.figure('fake', { pose: 'stand', head: { mouth: 'grin', mo: tw(lt, 0.4, 1.4, 0.2, 0.75), creepy: 1, brow: 'creepy', kajal: 0.6, open: 1 } }), F.x, F.y, F.s);
      const rl = place(C.figure('pooja', { pose: 'walkBack', t: 0.13 }), R.x, R.y, R.s);
      return fk + rl;
    },
    light: (T) => (Math.sin(T * 31) > 0.85 ? flash('#cfe8ff', 0.12) : ''),
  });
  // 28. "wo meri awaaz me bulati hai." — her whisper, tears
  shot(46.85, 49.0, 'b02', {
    cam: { s: [1.85, 1.98], ox: LAY.b02.pooja.x, oy: LAY.b02.pooja.y - 190 },
    draw: (T) => poojaSeat(T, { open: blink(T, 2), mouth: 'talk', mo: ampS(T) * 1.2, brow: 'worried', tears: 1, lookX: 0 }, { pose: 'hug', dx: Math.sin(T * 41) * 1.5 }),
  });
  // 29. "Bahar wali jhuki..." — she leans in at the open door
  shot(49.0, 50.5, 'b09', {
    cam: { s: [1.0, 1.08] },
    draw: (T, lt) => leaning(T, tw(lt, 0.1, 1.2, 0, 1, 'out'), 0.0, 1.0),
  });
  // 30. "aur muskurayi," — the smile spreads into the grin
  shot(50.5, 51.75, 'b09', {
    cam: { s: [1.35, 1.5], ox: LAY.b09.door.x, oy: LAY.b09.door.y },
    draw: (T, lt) => leaning(T, 1, tw(lt, 0.1, 0.8, 0.05, 1, 'inOut'), 1.0),
    hit: 51.3,
  });
  // 31. "Mujhe bhi ghar chhod doge?" — final close-up, then black
  shot(51.75, END, 'b09', {
    cam: { s: [1.7, 1.95], ox: LAY.b09.door.x, oy: LAY.b09.door.y + 40 },
    draw: (T, lt) => leaning(T, 1, clamp(0.88 + ampS(T) * 0.12, 0, 1), 1.0, tw(lt, 0, 1.3, 0, 8)),
    light: (T) => (T > 52.85 && T < 53.15 && Math.sin(T * 90) > 0.2 ? flash('#000', 0.55) : ''),
    hit: 53.15,
  });

  function leaning(T, k, grinK, creepy, extraTilt = 0) {
    const D = LAY.b09.door;
    const y = lerp(D.y - 520, D.y, k);
    const pf = C.PAL.fake, hairC = '#110b0a';
    const H2 = C.head(pf, { mouth: 'grin', mo: grinK, creepy, brow: 'creepy', kajal: 0.7, mess: 0.6, open: 1, eyeScale: 1.08 });
    const tilt = 16 + extraTilt + Math.sin(T * 1.7) * 1.5;
    const sway = Math.sin(T * 1.3) * 6;
    const hang = `<path d="M-120,-70 C-142,-176 142,-176 120,-70 C134,40 ${f(140 + sway)},210 ${f(130 + sway)},440 C114,452 98,436 84,448 C94,270 102,120 86,10 L-86,10 C-102,120 -94,270 ${f(-84 + sway)},448 C-98,436 -114,452 ${f(-130 + sway)},440 C-140,210 -134,40 -120,-70 Z" fill="${hairC}" stroke="${C.OUT}" stroke-width="3"/>` +
      `<path d="M112,40 C120,180 ${f(122 + sway)},300 ${f(116 + sway)},430 M100,60 C106,200 ${f(104 + sway)},320 ${f(98 + sway)},440 M-112,40 C-120,180 ${f(-122 + sway)},300 ${f(-116 + sway)},430 M-100,60 C-106,200 ${f(-104 + sway)},320 ${f(-98 + sway)},440" stroke="#3a2a24" stroke-width="2.4" fill="none" opacity=".7"/>`;
    const front = `<path d="M70,-20 C80,90 ${f(84 + sway)},200 ${f(78 + sway)},330 M-64,-10 C-76,100 ${f(-80 + sway)},210 ${f(-72 + sway)},330" stroke="${hairC}" stroke-width="7" fill="none" stroke-linecap="round"/>`;
    const headFront = H2.front.replace(new RegExp(pf.hair, 'g'), hairC);
    const handSvg = C.hand(pf, { x: D.x - 205, y: lerp(D.y - 260, D.y + 20, k), rot: 150, scale: 1.05, pose: 'claw' });
    const cid = C.uid('door');
    const headG = place(hang + `<g transform="rotate(${f(tilt)})">${headFront}</g>` + front, D.x, y, D.s);
    return `<clipPath id="${cid}"><path d="${LAY.b09.clip}"/></clipPath><g clip-path="url(#${cid})">${headG}</g>` + (k > 0.25 ? handSvg : '');
  }
  window.SHOTS = S;

  /* ---------- frame renderer ---------- */
  const stage = document.getElementById('stage');
  const cam = document.getElementById('cam');
  const bg = document.getElementById('bg');
  const chars = document.getElementById('chars');
  const lights = document.getElementById('lights');
  const grain = document.getElementById('grain');
  const capEl = document.getElementById('cap');
  const blk = document.getElementById('black');

  function caption(t) {
    const c = CAPS.find((c) => t >= c.t && t < c.end);
    if (!c || t >= BLACK_AT) return '';
    const age = t - c.t, pop = age < 0.09 ? 0.9 + (age / 0.09) * 0.1 : 1;
    const n = c.text.length, fs = Math.min(96, 960 / (n * 0.47));
    const fill = c.col === 'y' ? '#ffd23f' : '#ffffff';
    return `<g transform="translate(540,1450) scale(${pop.toFixed(3)})"><text x="0" y="0" text-anchor="middle" font-family="Anton" font-size="${f(fs)}" letter-spacing="1.5" fill="${fill}" stroke="#000" stroke-width="13" stroke-linejoin="round" paint-order="stroke" filter="url(#capsh)">${c.text}</text></g>`;
  }

  window.renderFrame = function (t) {
    const sh = S.find((s) => t >= s.t0 && t < s.t1) || S[S.length - 1];
    const lt = t - sh.t0, d = sh.t1 - sh.t0;
    // background
    const src = BG[sh.bg];
    if (bg.getAttribute('src') !== src) bg.setAttribute('src', src);
    const [bx, by] = sh.bgShift ? sh.bgShift(t, lt) : [0, 0];
    const br = sh.bgRot ? sh.bgRot(t, lt) : 0;
    bg.style.transform = `translate(${f(bx)}px,${f(by)}px) rotate(${f(br)}deg) scale(${sh.flip ? -1 : 1},1)`;
    const g = Object.assign({ bright: 1, sat: 1 }, sh.grade || {});
    bg.style.filter = `${sh.blur ? `blur(${sh.blur}px) ` : ''}brightness(${(sh.dim || 1) * g.bright}) saturate(${g.sat})`;
    // camera
    const c = Object.assign({ s: [1, 1], x: [0, 0], y: [0, 0], ox: 540, oy: 960, e: 'inOut' }, sh.cam || {});
    const k = E[c.e](clamp(lt / d, 0, 1));
    let sc = lerp(c.s[0], c.s[1], k), cx = lerp(c.x[0], c.x[1], k), cy = lerp(c.y[0], c.y[1], k);
    const shk = sh.shake ? sh.shake(t, lt) : 0;
    cx += noise(t, 3.1) * shk; cy += noise(t + 9, 2.7) * shk;
    cam.style.transformOrigin = `${c.ox}px ${c.oy}px`;
    cam.style.transform = `translate(${f(cx)}px,${f(cy)}px) scale(${sc.toFixed(4)})`;
    // characters
    const ng = Object.assign({ k: 0.3, b: 0.86 }, (LAY[sh.bg] && LAY[sh.bg].grade) || {}, sh.night || {});
    const nk = ng.k * (2 - g.sat), nb = ng.b * g.bright;
    const tl = ng.tint || [0.55, 0.85, 0.95], lw = [0.3, 0.59, 0.11];
    const row = (i) => [0, 1, 2].map((j) => ((i === j ? 1 - nk : 0) + nk * tl[i] * lw[j]) * nb).map((v) => v.toFixed(4)).join(' ');
    const mtx = `${row(0)} 0 0 ${row(1)} 0 0 ${row(2)} 0 0 0 0 0 1 0`;
    const body = sh.draw ? sh.draw(t, lt, d) : '';
    chars.innerHTML = body ? `<defs><filter id="ngt" x="-5%" y="-5%" width="110%" height="110%" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="${mtx}"/></filter>` +
      `<filter id="soft" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="30"/></filter>` +
      `<filter id="mirdim" color-interpolation-filters="sRGB"><feColorMatrix type="matrix" values="0.85 0 0 0 0 0 0.9 0 0 0 0 0 0.95 0 0 0 0 0 1 0"/></filter></defs>` +
      `<g filter="url(#ngt)">${body}</g>` : '';
    chars.style.filter = 'contrast(1.03)';
    // lights + flashes
    let L = sh.light ? sh.light(t, lt, d) : '';
    if (sh.flashIn !== undefined) L += flash(sh.flashCol || '#fff', clamp(sh.flashIn * (1 - lt / 0.22), 0, 1));
    if (sh.hit) L += flash('#fff', clamp(0.5 * (1 - (t - sh.hit) / 0.18), 0, 0.5) * (t >= sh.hit ? 1 : 0));
    lights.innerHTML = L;
    grain.style.backgroundImage = `url(assets/fx/grain${Math.floor(t * 24) % 8}.png)`;
    capEl.innerHTML = caption(t);
    blk.style.opacity = t >= BLACK_AT ? 1 : 0;
    return sh.bg;
  };
  window.FILM = { END, FPS, W, H };
})();
