// Captions, time chips, world-anchored badges, pop-up cards and screen effects (DOM over the WebGL canvas).
import * as THREE from 'three';
import { clamp, lerp, smooth, easeOut, easeIn, easeOutBack, prog, win, INK, drawBee } from './util.js';
import { camera, renderer, VW, VH } from './world.js';

const ol = (html) => `<span class="ol"><span class="s">${html}</span><span class="f">${html}</span></span>`;
const $ = (id) => document.getElementById(id);
const v3 = new THREE.Vector3();
function project(p) { v3.copy(p).project(camera); return [(v3.x * 0.5 + 0.5) * VW, (-v3.y * 0.5 + 0.5) * VH, v3.z]; }
function beeURL(o, w = 240, h = 160) { const c = document.createElement('canvas'); c.width = w; c.height = h; drawBee(c.getContext('2d'), w / 2 + 6, h / 2, 0, w * 0.62, 0, o); return c.toDataURL(); }

const ICON = {
  ff: `<svg viewBox="0 0 60 60"><g fill="#ffc928" stroke="${INK}" stroke-width="4" stroke-linejoin="round"><path d="M6 12 L28 30 L6 48 Z"/><path d="M30 12 L52 30 L30 48 Z"/></g></svg>`,
  rw: `<svg viewBox="0 0 60 60"><g fill="#ffc928" stroke="${INK}" stroke-width="4" stroke-linejoin="round"><path d="M54 12 L32 30 L54 48 Z"/><path d="M30 12 L8 30 L30 48 Z"/></g></svg>`,
  moon: `<svg viewBox="0 0 60 60"><path d="M40 8 A24 24 0 1 0 52 40 A19 19 0 1 1 40 8 Z" fill="#ffe27a" stroke="${INK}" stroke-width="4" stroke-linejoin="round"/></svg>`,
};
const MARK_OK = `<svg viewBox="0 0 60 60" width="64" height="64"><circle cx="30" cy="30" r="26" fill="#3fbf5f" stroke="${INK}" stroke-width="5"/><path d="M17 31 L26 40 L44 20" fill="none" stroke="#fff" stroke-width="7" stroke-linecap="round" stroke-linejoin="round"/></svg>`;
const MARK_NO = `<svg viewBox="0 0 60 60" width="64" height="64"><circle cx="30" cy="30" r="26" fill="#ec5a3c" stroke="${INK}" stroke-width="5"/><path d="M20 20 L40 40 M40 20 L20 40" stroke="#fff" stroke-width="7" stroke-linecap="round"/></svg>`;

function svgCircles() {
  let s = `<svg viewBox="0 0 200 160" width="200" height="160"><defs><clipPath id="cc"><rect x="4" y="4" width="192" height="152" rx="14"/></clipPath></defs><g clip-path="url(#cc)"><rect width="200" height="160" fill="#f59a86"/>`;
  for (let r = 0; r < 4; r++) for (let c = 0; c < 5; c++) s += `<circle cx="${18 + c * 42}" cy="${18 + r * 42}" r="19.5" fill="#f7c843" stroke="${INK}" stroke-width="3.5"/>`;
  return s + `</g><rect x="4" y="4" width="192" height="152" rx="14" fill="none" stroke="${INK}" stroke-width="5"/></svg>`;
}
function svgHexes() {
  let s = `<svg viewBox="0 0 200 160" width="200" height="160"><defs><clipPath id="hc"><rect x="4" y="4" width="192" height="152" rx="14"/></clipPath></defs><g clip-path="url(#hc)"><rect width="200" height="160" fill="#f0c25b"/>`;
  const R = 23, HW = Math.sqrt(3) * R, RH = 1.5 * R;
  for (let row = -1; row < 6; row++) for (let col = -1; col < 6; col++) {
    const cx = col * HW + (Math.abs(row) % 2 ? HW / 2 : 0) + 10, cy = row * RH + 12; let d = '';
    for (let k = 0; k < 6; k++) { const a = -Math.PI / 2 + (k * Math.PI) / 3; d += (k ? 'L' : 'M') + (cx + Math.cos(a) * R).toFixed(1) + ' ' + (cy + Math.sin(a) * R).toFixed(1); }
    s += `<path d="${d}Z" fill="#f7c843" stroke="${INK}" stroke-width="3.5"/>`;
  }
  return s + `</g><rect x="4" y="4" width="192" height="152" rx="14" fill="none" stroke="${INK}" stroke-width="5"/></svg>`;
}
const jar = (i) => `<svg class="pop" id="jar${i}" viewBox="0 0 50 60" width="50" height="60"><rect x="12" y="4" width="26" height="10" rx="3" fill="#c98a2e" stroke="${INK}" stroke-width="3.5"/><rect x="6" y="12" width="38" height="44" rx="10" fill="#f2a91f" stroke="${INK}" stroke-width="3.5"/><rect x="11" y="18" width="6" height="26" rx="3" fill="rgba(255,255,255,.5)"/><circle cx="27" cy="34" r="8.5" fill="#fff6d8" stroke="${INK}" stroke-width="2.5"/></svg>`;

export function initOverlay(C, TL, A) {
  const root = $('ui');
  const queenImg = beeURL({ queen: true }), beeImg = beeURL({});

  // ---------------- captions
  const chunks = [];
  { const W = TL.words; let i = 0;
    while (i < W.length) {
      const a = W[i], b = W[i + 1];
      const take = !a.brk && b && a.t.length <= 7 && b.t.length <= 7 ? 2 : 1;
      const ws = W.slice(i, i + take);
      chunks.push({ text: ws.map((w) => w.t).join(' '), s: ws[0].s, e: ws[ws.length - 1].e }); i += take;
    }
    chunks.forEach((c, k) => { const nx = chunks[k + 1]; c.end = nx ? (nx.s - c.e > 0.6 ? c.e + 0.3 : nx.s) : c.e + 0.8; });
  }

  // ---------------- chips
  const CHIPS = [[C.scouts, 'days ago', 'rw'], [C.follow, null], [C.week, 'week 1', 'ff'], [C.day3, 'day 3', 'ff'], [C.day9, 'day 9', 'ff'],
    [C.day21, 'day 21', 'ff'], [C.foragers, null], [C.night, 'all night', 'moon'], [C.sealHoney, null], [C.summer, 'summer', 'ff'],
    [C.fall, 'fall', 'ff'], [C.cold, 'winter', 'ff'], [C.end, null]];

  // ---------------- badges (anchored to 3D points)
  const BADGES = [
    { t0: C.tenK, t1: C.scouts - 0.1, big: '10,000', small: 'bees', anchor: A.swarm, dy: -200 },
    { t0: C.queenIn - 0.3, t1: C.empty - 0.1, big: 'queen', small: 'the only egg-layer', anchor: A.queen3D, dy: -125 },
    { t0: C.queenWork + 0.5, t1: C.checks + 0.4, big: 'queen', small: 'the only egg-layer', anchor: A.queenComb, dy: -175 },
    { t0: C.twoK, t1: C.body - 0.1, big: '2,000', small: 'eggs a day', anchor: A.queenComb, dy: -185 },
    { t0: C.clock - 0.3, t1: C.day9 - 0.1, big: '24/7', small: 'feeding', anchor: A.nurse, dy: -175 },
    { t0: C.newBee, t1: C.foragers, big: '21 days', small: 'egg → bee', anchor: A.heroCell, dy: -210 },
    { t0: C.trip + 0.2, t1: C.carries, big: (t) => `${A.heroCount(t)} ${A.heroCount(t) === 1 ? 'flower' : 'flowers'}`, small: 'every trip', anchor: A.heroBee, dy: -160 },
    { t0: C.deg - 0.2, t1: C.fall - 0.15, big: '95°F', small: '35°C', anchor: A.brood, dy: -240 },
    { t0: C.sixtyLb, t1: C.cold - 0.2, big: '60 lb', small: '27 kg of honey', anchor: A.hiveTop, dy: -150 },
  ];
  const badgeRoot = document.createElement('div'); root.appendChild(badgeRoot);
  BADGES.forEach((b) => { b.el = document.createElement('div'); b.el.className = 'badge'; badgeRoot.appendChild(b.el); b.last = null; });

  // highlight rings
  const RINGS = [
    { t0: C.queenIn - 0.3, t1: C.empty - 0.2, anchor: A.queen3D, size: 95 },
    { t0: C.queenWork + 0.3, t1: C.checks + 0.6, anchor: A.queenComb, size: 190 },
  ];
  RINGS.forEach((r) => { r.el = document.createElement('div'); r.el.className = 'ring'; root.insertBefore(r.el, badgeRoot); });

  // "no bees / no honey" icons
  const NO = [
    { t0: C.noBees, anchor: A.noLeft, html: `<img src="${beeImg}" width="120">` },
    { t0: C.noHoney, anchor: A.noRight, html: jar('X').replace('width="50" height="60"', 'width="96" height="115"') },
  ];
  NO.forEach((n) => {
    n.el = document.createElement('div'); n.el.className = 'noicon';
    n.el.innerHTML = `<div class="pic">${n.html}</div><svg class="slash" viewBox="0 0 100 100"><circle cx="50" cy="50" r="43" fill="none" stroke="#e8432c" stroke-width="10"/><path d="M20 20 L80 80" stroke="#e8432c" stroke-width="10" stroke-linecap="round"/></svg>`;
    root.insertBefore(n.el, badgeRoot);
  });

  // ---------------- cards
  const cards = document.createElement('div'); cards.id = 'cards'; root.appendChild(cards);
  cards.innerHTML = `
  <div class="card" id="cardHex">
    <div class="pair">
      <div class="opt"><div class="pic">${svgCircles()}<div class="mark" id="mkNo">${MARK_NO}</div></div><div class="lbl">${ol('circles')}</div></div>
      <div class="opt"><div class="pic">${svgHexes()}<div class="mark" id="mkOk">${MARK_OK}</div></div><div class="lbl">${ol('hexagons')}</div></div>
    </div>
    <div class="sub pop" id="hexSub">${ol('no gaps · least wax')}</div>
  </div>
  <div class="card" id="cardWax">
    <div class="row"><div class="jars">${[0, 1, 2, 3, 4, 5, 6, 7].map(jar).join('')}</div>
      <div class="arrow">${ol('→')}</div>
      <svg class="pop" id="waxBlock" viewBox="0 0 120 90" width="120" height="90"><rect x="6" y="14" width="108" height="70" rx="14" fill="#fff1c8" stroke="${INK}" stroke-width="5"/><path d="M6 36 Q60 26 114 36" fill="none" stroke="#e5c77f" stroke-width="4"/><ellipse cx="36" cy="52" rx="15" ry="6" fill="rgba(255,255,255,.85)"/></svg></div>
    <div class="sub">${ol('<span class="y">8 lb</span> honey → <span class="y">1 lb</span> wax')}</div>
    <div class="tiny">${ol('3.6 kg → 0.45 kg')}</div>
  </div>
  <div class="card" id="cardScale">
    <svg viewBox="0 0 380 235" width="380" height="235">
      <path d="M190 72 L162 205 L218 205 Z" fill="#c9ced3" stroke="${INK}" stroke-width="5" stroke-linejoin="round"/>
      <rect x="128" y="200" width="124" height="18" rx="9" fill="#a3a8ad" stroke="${INK}" stroke-width="5"/>
      <g id="beam"><rect x="45" y="62" width="290" height="14" rx="7" fill="#e9b46e" stroke="${INK}" stroke-width="5"/></g>
      <circle cx="190" cy="69" r="9" fill="#fff" stroke="${INK}" stroke-width="4"/>
      <g id="panL"><path d="M0 0 L-42 66 M0 0 L42 66" stroke="${INK}" stroke-width="3.5"/><image href="${queenImg}" x="-52" y="20" width="104" height="70"/><path d="M-56 66 Q0 98 56 66 Z" fill="#dfe5ea" stroke="${INK}" stroke-width="5" stroke-linejoin="round"/></g>
      <g id="panR"><path d="M0 0 L-42 66 M0 0 L42 66" stroke="${INK}" stroke-width="3.5"/><g id="eggs"></g><path d="M-56 66 Q0 98 56 66 Z" fill="#dfe5ea" stroke="${INK}" stroke-width="5" stroke-linejoin="round"/></g>
    </svg>
    <div class="sub">${ol('<span class="y">2,000 eggs</span> ≈ her weight')}</div>
  </div>
  <div class="card" id="cardStomach">
    <svg viewBox="0 0 300 170" width="300" height="170">
      <defs><clipPath id="stomClip"><rect id="stomRect" x="60" y="125" width="110" height="0"/></clipPath></defs>
      <ellipse cx="150" cy="38" rx="62" ry="22" fill="rgba(225,240,255,.8)" stroke="${INK}" stroke-width="4" transform="rotate(-12 150 38)"/>
      <path d="M190 120 L182 158 M205 118 L210 156 M222 114 L236 150" stroke="${INK}" stroke-width="5" stroke-linecap="round"/>
      <ellipse cx="102" cy="95" rx="76" ry="50" fill="#fff6dc" stroke="${INK}" stroke-width="5"/>
      <path d="M70 50 Q60 95 70 140 M105 46 Q95 95 105 144" fill="none" stroke="rgba(43,29,16,.25)" stroke-width="8"/>
      <circle cx="112" cy="95" r="31" fill="#fff" stroke="${INK}" stroke-width="4"/>
      <circle cx="112" cy="95" r="29" fill="#f5b31f" clip-path="url(#stomClip)"/>
      <circle cx="198" cy="88" r="32" fill="#c88a2c" stroke="${INK}" stroke-width="5"/>
      <circle cx="252" cy="94" r="24" fill="#2b1d10" stroke="${INK}" stroke-width="5"/>
      <path d="M262 74 Q272 50 288 44" fill="none" stroke="${INK}" stroke-width="4" stroke-linecap="round"/>
    </svg>
    <div class="sub">${ol('<span class="y">honey stomach</span>')}</div>
  </div>
  <div class="card" id="cardTsp">
    <svg viewBox="0 0 330 150" width="330" height="150">
      <rect x="150" y="62" width="175" height="24" rx="12" fill="#dfe5ea" stroke="${INK}" stroke-width="5" transform="rotate(-8 150 74)"/>
      <ellipse cx="95" cy="80" rx="82" ry="52" fill="#e9eef2" stroke="${INK}" stroke-width="6"/>
      <ellipse cx="95" cy="82" rx="62" ry="36" fill="#cfd8df"/>
      <g id="tspDrop"><path d="M95 70 C 90 79, 89 85, 95 88 C 101 85, 100 79, 95 70 Z" fill="#f2a91f" stroke="${INK}" stroke-width="2.5"/></g>
    </svg>
    <div class="big">${ol('<span class="y">1/12</span> tsp')}</div>
    <div class="tiny">${ol('of honey in her whole life')}</div>
  </div>`;
  { let eggs = ''; for (let i = 0; i < 18; i++) { const x = -36 + (i % 6) * 14.5 + (Math.floor(i / 6) % 2) * 6, y = 60 - Math.floor(i / 6) * 9; eggs += `<ellipse class="egg" cx="${x}" cy="${y}" rx="6" ry="4.2" fill="#fffdf3" stroke="${INK}" stroke-width="2"/>`; } $('eggs').innerHTML = eggs; }

  // top bars
  const bars = document.createElement('div'); root.appendChild(bars);
  bars.innerHTML = `
  <div class="topbar" id="life">
    <div class="lbl">${ol('egg → bee')}</div>
    <div class="track"><div class="fill" id="lifeFill"></div></div>
    <div class="ticks4"><span style="left:0%">egg</span><span style="left:14.3%">larva</span><span style="left:42.9%">capped</span><span style="left:100%">bee</span></div>
  </div>
  <div class="topbar" id="colony">
    <div class="lbl">${ol('colony')}<span class="num" id="colNum"></span></div>
    <div class="track"><div class="fill" id="colFill"></div></div>
    <div class="ticks"><span>0</span><span>20k</span><span>40k</span><span>60k</span></div>
  </div>`;

  // screen effects
  const fx = document.createElement('div'); fx.innerHTML = `<div id="vignette"></div><div id="night"></div><div id="flash"></div>`; root.insertBefore(fx, root.firstChild);

  const capEl = $('cap'), chipEl = $('chip'), chipIcon = $('chipicon'), chipText = $('chiptext');
  let lastCap = null, lastChip = null;
  const pop = (el, k) => { el.style.transform = `scale(${Math.max(0, k)})`; };
  const cardShow = (el, t, t0, t1) => {
    const k = easeOutBack(prog(t, t0, t0 + 0.35)) * (1 - easeIn(prog(t, t1 - 0.25, t1)));
    el.style.opacity = k > 0.01 ? 1 : 0; el.style.transform = `translate(-50%,0) scale(${Math.max(0, k)})`; return k;
  };
  const barShow = (el, t, t0, t1) => { const k = easeOutBack(prog(t, t0, t0 + 0.35)) * (1 - easeIn(prog(t, t1 - 0.25, t1))); el.style.opacity = k > 0.01 ? 1 : 0; el.style.transform = `scale(${Math.max(0, k)})`; return k; };

  function update(t) {
    // captions
    const ch = chunks.find((c) => t >= c.s && t < c.end);
    const key = ch ? ch.text + ch.s : '';
    if (key !== lastCap) { capEl.innerHTML = ch ? ol(ch.text) : ''; lastCap = key; }
    if (ch) capEl.firstChild.style.transform = `scale(${0.82 + 0.18 * easeOutBack(prog(t, ch.s, ch.s + 0.13))})`;

    // chip
    const cur = [...CHIPS].reverse().find(([ct]) => t >= ct);
    if (cur && cur[1]) {
      if (cur[1] !== lastChip) { chipText.innerHTML = ol(cur[1]); chipIcon.innerHTML = ICON[cur[2]]; lastChip = cur[1]; }
      chipEl.style.opacity = 1; chipEl.style.transform = `scale(${easeOutBack(prog(t, cur[0], cur[0] + 0.3))})`;
    } else { chipEl.style.opacity = 0; lastChip = null; }

    // badges
    for (const b of BADGES) {
      if (t < b.t0 || t > b.t1) { b.el.style.opacity = 0; continue; }
      const big = typeof b.big === 'function' ? b.big(t) : b.big;
      if (big !== b.last) { b.el.innerHTML = `<div class="big">${ol(big)}</div><div class="small">${ol(b.small)}</div>`; b.last = big; }
      const [x, y] = project(b.anchor(t));
      const k = easeOutBack(prog(t, b.t0, b.t0 + 0.3)) * (1 - easeIn(prog(t, b.t1 - 0.2, b.t1)));
      b.el.style.opacity = 1;
      b.el.style.left = `${clamp(x + (b.dx || 0), 165, VW - 165)}px`; b.el.style.top = `${clamp(y + b.dy, 330, VH - 560)}px`;
      b.el.style.transform = `translate(-50%,-50%) scale(${Math.max(0, k)})`;
    }
    for (const r of RINGS) {
      const a = win(t, r.t0, r.t1, 0.25, 0.25);
      if (a <= 0) { r.el.style.opacity = 0; continue; }
      const [x, y] = project(r.anchor(t)); const s = r.size * (1 + 0.08 * Math.sin(t * 7));
      Object.assign(r.el.style, { opacity: a, left: `${x}px`, top: `${y}px`, width: `${s}px`, height: `${s}px` });
    }
    for (const n of NO) {
      const k = easeOutBack(prog(t, n.t0, n.t0 + 0.3)) * (1 - easeIn(prog(t, C.swarm - 0.45, C.swarm - 0.1)));
      if (k <= 0.01) { n.el.style.opacity = 0; continue; }
      const [x, y] = project(n.anchor(t)); const wob = t > C.nothing && t < C.nothing + 0.6 ? Math.sin((t - C.nothing) * 40) * 8 * (1 - (t - C.nothing) / 0.6) : 0;
      Object.assign(n.el.style, { opacity: 1, left: `${x}px`, top: `${y}px`, transform: `translate(-50%,-50%) rotate(${wob}deg) scale(${k})` });
    }

    // cards
    if (cardShow($('cardHex'), t, C.whyHex - 0.1, C.expensive - 0.15) > 0) {
      pop($('mkNo'), easeOutBack(prog(t, C.because, C.because + 0.3)));
      pop($('mkOk'), easeOutBack(prog(t, C.because + 0.5, C.because + 0.8)));
      pop($('hexSub'), easeOutBack(prog(t, C.because + 1.2, C.because + 1.5)));
    }
    if (cardShow($('cardWax'), t, C.expensive + 0.3, C.week - 0.1) > 0) {
      for (let i = 0; i < 8; i++) pop($('jar' + i), easeOutBack(prog(t, C.eight - 0.2 + i * 0.07, C.eight + 0.1 + i * 0.07)));
      pop($('waxBlock'), easeOutBack(prog(t, C.onePound, C.onePound + 0.3)));
    }
    if (cardShow($('cardScale'), t, C.body - 0.1, C.day3 - 0.05) > 0) {
      const e = prog(t, C.body + 0.2, C.body + 1.3);
      const ang = -13 * (1 - easeOut(e)) + Math.sin(prog(t, C.body + 1.0, C.body + 2.2) * Math.PI * 3) * 3 * (1 - prog(t, C.body + 1.0, C.body + 2.2)) * (e > 0.9 ? 1 : 0);
      const rad = (ang * Math.PI) / 180, cx = Math.cos(rad) * 135, sy = Math.sin(rad) * 135;
      $('beam').setAttribute('transform', `rotate(${ang} 190 69)`);
      $('panL').setAttribute('transform', `translate(${190 - cx} ${69 - sy})`);
      $('panR').setAttribute('transform', `translate(${190 + cx} ${69 + sy})`);
      document.querySelectorAll('#eggs .egg').forEach((el, i) => { el.style.opacity = t > C.body - 0.1 + i * 0.06 ? 1 : 0; });
    }
    if (cardShow($('cardStomach'), t, C.carries, C.inside - 0.15) > 0) {
      const lv = smooth(prog(t, C.carries + 0.5, C.stomach + 0.6));
      $('stomRect').setAttribute('y', 126 - 62 * lv); $('stomRect').setAttribute('height', 62 * lv);
    }
    if (cardShow($('cardTsp'), t, C.tsp - 0.3, C.summer - 0.1) > 0) {
      const s = 1 + 0.12 * Math.sin(t * 5);
      $('tspDrop').setAttribute('transform', `translate(95 80) scale(${s}) translate(-95 -80)`);
    }

    // life-cycle bar
    if (barShow($('life'), t, C.day3, C.foragers) > 0) {
      const d = lerp(0, 3, easeOut(prog(t, C.day3, C.day3 + 0.6))) + lerp(0, 6, easeOut(prog(t, C.day9, C.day9 + 0.6))) + lerp(0, 12, easeOut(prog(t, C.day21, C.day21 + 0.8)));
      $('lifeFill').style.width = `${(d / 21) * 100}%`;
    }
    // colony counter
    if (barShow($('colony'), t, C.summer, C.warm - 0.1) > 0) {
      const n = Math.round(lerp(10000, 60000, smooth(prog(t, C.summer + 0.2, C.sixtyK + 0.9))) / 100) * 100;
      const label = `${n.toLocaleString('en-US')} bees`;
      if ($('colNum').dataset.v !== label) { $('colNum').innerHTML = ol(label); $('colNum').dataset.v = label; }
      $('colFill').style.width = `${(n / 60000) * 100}%`;
    }

    // screen effects: flashback (sepia + flash), night tint
    const fb = win(t, C.scouts, C.follow, 0.12, 0.12);
    renderer.domElement.style.filter = fb > 0 ? `sepia(${0.7 * fb}) saturate(${1 - 0.25 * fb}) brightness(${1 + 0.04 * fb})` : 'none';
    $('vignette').style.opacity = fb * 0.75;
    const fl = Math.max(0, 1 - Math.abs(t - C.scouts) / 0.2, 1 - Math.abs(t - C.follow) / 0.2);
    $('flash').style.opacity = fl * 0.85;
    $('night').style.opacity = win(t, C.night - 0.3, C.sealHoney + 0.2, 0.5, 0.6) * 0.3;
  }

  // sound events for the audio track
  const pops = [...BADGES.map((b) => b.t0), ...NO.map((n) => n.t0), C.whyHex, C.because, C.because + 0.5, C.expensive + 0.3,
    ...[0, 1, 2, 3, 4, 5, 6, 7].map((i) => C.eight - 0.15 + i * 0.07), C.onePound, C.body, C.carries, C.tsp - 0.3, C.day3, C.summer];
  const ticks = CHIPS.filter((c) => c[1]).map((c) => c[0]);
  return { update, pops, ticks };
}
