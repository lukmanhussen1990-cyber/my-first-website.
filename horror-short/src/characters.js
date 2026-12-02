/* Characters for the horror short, drawn entirely in code (SVG).
   Pooja (real), Pooja (fake / chudail), Vicky, and the narrator ("me").
   Every function returns an SVG markup string. Units: a character's neck
   base is (0,0); the head centre sits at (0,-166); feet reach y≈920. */
(function (G) {
  'use strict';
  let ID = 0;
  const uid = (p) => `${p || 'u'}${++ID}`;
  const OUT = '#17100e';
  const f = (n) => Math.round(n * 10) / 10;
  const clamp = (v, a, b) => Math.max(a, Math.min(b, v));
  const lerp = (a, b, t) => a + (b - a) * t;
  const R = Math.PI / 180;
  const P = (d, fill, sw = 3, stroke = OUT, extra = '') =>
    `<path d="${d}" fill="${fill}" stroke="${stroke}" stroke-width="${sw}" stroke-linejoin="round" stroke-linecap="round" ${extra}/>`;
  const L = (x1, y1, x2, y2, w, col, extra = '') =>
    `<line x1="${f(x1)}" y1="${f(y1)}" x2="${f(x2)}" y2="${f(y2)}" stroke="${col}" stroke-width="${f(w)}" stroke-linecap="round" ${extra}/>`;

  const PAL = {
    pooja: {
      sex: 'f', skin: '#a3684b', shade: '#7b4632', hair: '#1a1210', hairHi: '#4b3429',
      lips: '#9a2c43', lipsLo: '#b8475f', iris: '#3a2214', liner: true, makeup: true,
      top: '#7d1e2e', topLo: '#55121d', topHi: '#a03247',
      pants: '#40618a', pantsLo: '#2c4669', pantsHi: '#5a7ba3', shoes: '#ece8e1',
      nails: '#9a2c43', gold: '#d9b56b', strap: '#141214',
    },
    vicky: {
      sex: 'm', skin: '#8c5a3d', shade: '#683e29', hair: '#141010', hairHi: '#3a2e29',
      lips: '#6d3a2e', iris: '#2f1c12', stubble: true,
      jacket: '#2b3039', jacketLo: '#1c1f25', jacketHi: '#424955', tee: '#e7e2d8', teeLo: '#c4bcad',
      chain: '#c9ccd2', steel: '#b9bec6', pants: '#2a2c30', pantsLo: '#1d1f22', shoes: '#d8d4cc',
    },
    me: {
      sex: 'm', skin: '#94603f', shade: '#70452d', hair: '#16110f', hairHi: '#3a2c24',
      lips: '#6e3b2e', iris: '#2f1c12', curly: true, beard: true,
      hoodie: '#59616c', hoodieLo: '#40464f', hoodieHi: '#717a86',
      pants: '#2a2c30', pantsLo: '#1d1f22', shoes: '#d8d4cc',
    },
  };
  PAL.fake = Object.assign({}, PAL.pooja, {
    skin: '#94705f', shade: '#6c4c40', creepy: true, nails: '#2b1418', longNails: true, iris: '#1d1410',
  });

  const FACE_D =
    'M-96,-45 C-102,10 -94,55 -70,88 C-48,116 -24,126 0,126 C24,126 48,116 70,88 ' +
    'C94,55 102,10 96,-45 C90,-125 -90,-125 -96,-45 Z';

  const EXPR = {
    open: 1, lookX: 0, lookY: 0, brow: 'neutral', mouth: 'neutral', mo: 0.5,
    tears: 0, kajal: 0, hairOver: 0, pitch: 0, mess: 0, eyeScale: 1, creepy: 0,
    glow: 0, glowX: 0, glowY: 60, glowCol: '#bdf3ff', blush: 1, hang: 0,
  };

  /* ---------------- EYES ---------------- */
  function eye(s, p, e, id) {
    const sc = e.eyeScale;
    const ex = 40 * s, ey = e.pitch * 16;
    const w = 26 * sc;
    const hh = 16.5 * sc * (e.creepy ? 1.2 : 1);
    const open = clamp(e.open, 0, 1);
    const xi = ex - s * w, xo = ex + s * w;
    const yi = ey + 1, yo = ey - (p.sex === 'f' ? 4 : 2);
    const dx = xo - xi;
    let o = '';
    if (p.makeup) { // soft eyeshadow
      o += `<path d="M${f(xi)},${f(yi - 2)} C${f(xi + dx * 0.25)},${f(ey - 30)} ${f(xi + dx * 0.8)},${f(ey - 32)} ${f(xo + s * 6)},${f(yo - 6)} C${f(xi + dx * 0.7)},${f(ey - 14)} ${f(xi + dx * 0.3)},${f(ey - 14)} ${f(xi)},${f(yi - 2)} Z" fill="#4e2433" opacity=".38"/>`;
    }
    if (open < 0.14) {
      const d = `M${f(xi)},${f(yi)} C${f(xi + dx * 0.3)},${f(ey + 7)} ${f(xi + dx * 0.7)},${f(ey + 7)} ${f(xo)},${f(yo + 2)}`;
      o += `<path d="${d}" fill="none" stroke="${OUT}" stroke-width="4.5" stroke-linecap="round"/>`;
      if (p.sex === 'f') {
        o += L(xo, yo + 2, xo + s * 9, yo + 7, 2.4, OUT) + L(xo - s * 7, yo + 5, xo - s * 3, yo + 12, 2.2, OUT);
      }
      return o;
    }
    const h = hh * open;
    const top = `M${f(xi)},${f(yi)} C${f(xi + dx * 0.25)},${f(ey - h * 1.35)} ${f(xi + dx * 0.75)},${f(ey - h * 1.35)} ${f(xo)},${f(yo)}`;
    const bot = ` C${f(xi + dx * 0.72)},${f(ey + h * 1.02)} ${f(xi + dx * 0.28)},${f(ey + h * 1.02)} ${f(xi)},${f(yi)}`;
    const shape = top + bot + ' Z';
    const cid = `${id}e${s > 0 ? 'r' : 'l'}`;
    o += `<clipPath id="${cid}"><path d="${shape}"/></clipPath>`;
    o += `<path d="${shape}" fill="${e.creepy ? '#e4dfd3' : '#f4efe7'}"/>`;
    const ir = (e.creepy ? 9.5 : 13.5) * sc, pr = (e.creepy ? 3 : 6.6) * sc;
    const ix = ex + e.lookX * 9 * sc, iy = ey + e.lookY * 5 * sc + 1.5;
    o += `<g clip-path="url(#${cid})">` +
      `<circle cx="${f(ix)}" cy="${f(iy)}" r="${f(ir)}" fill="${p.iris}" stroke="#120a06" stroke-width="2"/>` +
      `<circle cx="${f(ix)}" cy="${f(iy)}" r="${f(pr)}" fill="#090605"/>` +
      (e.creepy ? `<circle cx="${f(ix - 2)}" cy="${f(iy - 2)}" r="1.4" fill="#fff" opacity=".8"/>`
        : `<circle cx="${f(ix - 4 * sc)}" cy="${f(iy - 5 * sc)}" r="${f(3.4 * sc)}" fill="#fff"/>`) +
      `<ellipse cx="${f(ex)}" cy="${f(ey - h * 0.95)}" rx="${f(w * 1.1)}" ry="${f(h * 0.55)}" fill="#000" opacity=".14"/>` +
      `</g>`;
    o += `<path d="${top}" fill="none" stroke="${OUT}" stroke-width="${p.sex === 'f' ? 5.2 : 4.2}" stroke-linecap="round"/>`;
    o += `<path d="M${f(xo)},${f(yo)}${bot}" fill="none" stroke="${OUT}" stroke-width="${p.liner ? 2.4 : 1.6}" opacity="${p.liner ? 0.85 : 0.65}"/>`;
    if (p.liner) {
      o += `<path d="M${f(xo - s * 9)},${f(yo - 2.5)} L${f(xo + s * 15)},${f(yo - 10)} L${f(xo - s * 1)},${f(yo + 2)} Z" fill="${OUT}"/>`;
      o += L(xi + dx * 0.62, ey - h * 1.02, xi + dx * 0.66, ey - h * 1.02 - 7, 2, OUT) +
        L(xi + dx * 0.8, ey - h * 0.85, xi + dx * 0.87, ey - h * 0.85 - 6, 2, OUT);
    }
    return o;
  }

  function brow(s, p, e) {
    const by = -40 + e.pitch * 16;
    let yi = by, yo = by + 2;
    switch (e.brow) {
      case 'worried': yi -= 9; yo += 3; break;
      case 'angry': yi += 7; yo -= 5; break;
      case 'raised': yi -= 10; yo -= 7; break;
      case 'sad': yi -= 7; yo += 6; break;
      case 'creepy': yi -= 3; yo -= 11; break;
    }
    const xi = 15 * s, xo = 66 * s, xm = 42 * s;
    const th = p.sex === 'f' ? 7 : 10.5;
    const ym = (yi + yo) / 2 - (e.brow === 'angry' ? 1 : 5);
    return `<path d="M${f(xi)},${f(yi + th / 2)} C${f(xi)},${f(yi - th / 2)} ${f(xm)},${f(ym - th * 0.85)} ${f(xo)},${f(yo)} C${f(xm)},${f(ym + th * 0.25)} ${f(xi + s * 8)},${f(yi + th * 0.6)} ${f(xi)},${f(yi + th / 2)} Z" fill="${p.hair}" stroke="${OUT}" stroke-width="1.4"/>`;
  }

  /* ---------------- MOUTH ---------------- */
  function openMouth(p, my, W, H, cu, opt) {
    const fem = p.sex === 'f';
    const top = `M${f(-W)},${f(my - cu)} C${f(-W * 0.45)},${f(my - H * 0.22 - cu * 0.3)} ${f(W * 0.45)},${f(my - H * 0.22 - cu * 0.3)} ${f(W)},${f(my - cu)}`;
    const d = top + ` C${f(W * 0.62)},${f(my + H * 1.1)} ${f(-W * 0.62)},${f(my + H * 1.1)} ${f(-W)},${f(my - cu)} Z`;
    const cid = uid('m');
    let s = `<clipPath id="${cid}"><path d="${d}"/></clipPath><path d="${d}" fill="#2a0b0e"/><g clip-path="url(#${cid})">`;
    if (opt.teethTop) s += `<rect x="${f(-W)}" y="${f(my - H * 0.6 - cu)}" width="${f(2 * W)}" height="${f(H * 0.52 + cu * 0.7)}" fill="#f1ebe1"/>`;
    if (opt.teethBot) s += `<rect x="${f(-W)}" y="${f(my + H * 0.74)}" width="${f(2 * W)}" height="${f(H * 0.6)}" fill="#e7e0d4"/>`;
    if (opt.tongue) s += `<ellipse cx="0" cy="${f(my + H * 0.98)}" rx="${f(W * 0.62)}" ry="${f(H * 0.34)}" fill="#a6404d"/>`;
    s += `</g>`;
    if (fem) s += `<path d="${d}" fill="none" stroke="${p.lips}" stroke-width="7.5" stroke-linejoin="round"/>`;
    s += `<path d="${d}" fill="none" stroke="${OUT}" stroke-width="2.6" stroke-linejoin="round"/>`;
    return s;
  }

  function mouth(p, e) {
    const my = 86 + e.pitch * 16;
    const fem = p.sex === 'f';
    const o = clamp(e.mo, 0, 1);
    switch (e.mouth) {
      case 'smile': {
        if (fem) {
          return P(`M-29,${my - 5} C-18,${my - 9} -9,${my - 9} 0,${my - 5} C9,${my - 9} 18,${my - 9} 29,${my - 5} C16,${my + 3} -16,${my + 3} -29,${my - 5} Z`, p.lips, 2) +
            P(`M-28,${my - 4} C-16,${my + 14} 16,${my + 14} 28,${my - 4} C14,${my + 3} -14,${my + 3} -28,${my - 4} Z`, p.lipsLo, 2) +
            `<path d="M-8,${my + 7} C-3,${my + 9} 3,${my + 9} 8,${my + 7}" stroke="#fff" stroke-opacity=".35" stroke-width="2.4" fill="none" stroke-linecap="round"/>`;
        }
        return `<path d="M-30,${my - 6} C-14,${my + 8} 14,${my + 8} 30,${my - 6}" fill="none" stroke="${OUT}" stroke-width="3.2" stroke-linecap="round"/>` +
          `<path d="M-12,${my + 10} C-4,${my + 13} 4,${my + 13} 12,${my + 10}" fill="none" stroke="${OUT}" stroke-width="2" opacity=".45" stroke-linecap="round"/>`;
      }
      case 'frown':
        if (fem) {
          return P(`M-26,${my + 3} C-16,${my - 7} -8,${my - 8} 0,${my - 4} C8,${my - 8} 16,${my - 7} 26,${my + 3} C14,${my + 1} -14,${my + 1} -26,${my + 3} Z`, p.lips, 2) +
            P(`M-25,${my + 3} C-14,${my + 13} 14,${my + 13} 25,${my + 3} C12,${my + 2} -12,${my + 2} -25,${my + 3} Z`, p.lipsLo, 2);
        }
        return `<path d="M-24,${my + 5} C-10,${my - 4} 10,${my - 4} 24,${my + 5}" fill="none" stroke="${OUT}" stroke-width="3.2" stroke-linecap="round"/>`;
      case 'talk': return openMouth(p, my, 15 + 6 * o, 5 + 22 * o, 0, { teethTop: o > 0.35 });
      case 'whisper': return openMouth(p, my, 13, 6 + 4 * o, 0, {});
      case 'o': return openMouth(p, my, 12 + 3 * o, 16 + 10 * o, 0, {});
      case 'laugh': return openMouth(p, my, 30, 24, 8, { teethTop: true, tongue: true });
      case 'scream': return openMouth(p, my, 26 + 4 * o, 40 + 14 * o, -2, { teethTop: true, teethBot: true, tongue: true });
      case 'grin': return grin(p, e, my);
      default: {
        if (fem) {
          return P(`M-27,${my} C-18,${my - 7} -9,${my - 9} 0,${my - 4} C9,${my - 9} 18,${my - 7} 27,${my} C14,${my + 2} -14,${my + 2} -27,${my} Z`, p.lips, 2) +
            P(`M-25,${my + 1} C-15,${my + 15} 15,${my + 15} 25,${my + 1} C12,${my + 3} -12,${my + 3} -25,${my + 1} Z`, p.lipsLo, 2) +
            `<path d="M-8,${my + 8} C-3,${my + 10} 3,${my + 10} 8,${my + 8}" stroke="#fff" stroke-opacity=".35" stroke-width="2.4" fill="none" stroke-linecap="round"/>`;
        }
        return `<path d="M-22,${my} C-8,${my + 4} 8,${my + 4} 22,${my}" fill="none" stroke="${OUT}" stroke-width="3" stroke-linecap="round"/>` +
          `<path d="M-12,${my + 10} C-4,${my + 13} 4,${my + 13} 12,${my + 10}" fill="none" stroke="${OUT}" stroke-width="2" opacity=".4" stroke-linecap="round"/>`;
      }
    }
  }

  function grin(p, e, my) {
    const k = clamp(e.mo, 0, 1); // 0 = closed smirk ... 1 = full horror grin
    const W = lerp(34, 80, k), cu = lerp(6, 32, k), H = lerp(6, 46, k);
    const d = `M${f(-W)},${f(my - cu)} C${f(-W * 0.5)},${f(my + 2)} ${f(W * 0.5)},${f(my + 2)} ${f(W)},${f(my - cu)} C${f(W * 0.6)},${f(my + H)} ${f(-W * 0.6)},${f(my + H)} ${f(-W)},${f(my - cu)} Z`;
    const cid = uid('g');
    let s = `<clipPath id="${cid}"><path d="${d}"/></clipPath><path d="${d}" fill="#f0e9dc"/><g clip-path="url(#${cid})">`;
    for (let x = -W + 6; x < W; x += 10.5) {
      s += L(x, my - 60, x + x * 0.04, my + 70, 1.7, '#6b5a4c');
    }
    s += `<path d="M${f(-W)},${f(my - cu * 0.78)} C${f(-W * 0.45)},${f(my + H * 0.42)} ${f(W * 0.45)},${f(my + H * 0.42)} ${f(W)},${f(my - cu * 0.78)}" fill="none" stroke="#2a0b0e" stroke-width="${f(lerp(2, 5, k))}"/>`;
    s += `<rect x="${f(-W)}" y="${f(my - 70)}" width="${f(2 * W)}" height="140" fill="#000" opacity="${p.creepy ? 0.06 : 0}"/></g>`;
    if (p.sex === 'f') s += `<path d="${d}" fill="none" stroke="${p.lips}" stroke-width="4.5"/>`;
    s += `<path d="${d}" fill="none" stroke="${OUT}" stroke-width="3"/>`;
    if (k > 0.4) {
      for (const sg of [-1, 1]) {
        s += `<path d="M${f(sg * (W + 6))},${f(my - cu - 12)} C${f(sg * (W + 13))},${f(my - cu + 2)} ${f(sg * (W + 9))},${f(my - cu + 14)} ${f(sg * (W - 1))},${f(my - cu + 20)}" fill="none" stroke="${OUT}" stroke-width="2.6" stroke-linecap="round" opacity="${f(k)}"/>`;
      }
    }
    return s;
  }

  function tears(s, e) {
    const ex = 40 * s, y0 = 15 + e.pitch * 16;
    const x0 = ex - s * 9;
    let o = '';
    if (e.tears > 0) {
      o += `<path d="M${f(x0)},${f(y0)} C${f(x0 - s * 3)},${f(y0 + 20)} ${f(x0 + s * 4)},${f(y0 + 40)} ${f(x0 - s * 1)},${f(y0 + 60)}" stroke="#d8f0f7" stroke-opacity="${f(0.85 * e.tears)}" stroke-width="5" fill="none" stroke-linecap="round"/>` +
        `<path d="M${f(x0 - s * 1)},${f(y0 + 58)} C${f(x0 - s * 6)},${f(y0 + 66)} ${f(x0 - s * 5)},${f(y0 + 74)} ${f(x0 - s * 1)},${f(y0 + 74)} C${f(x0 + s * 3)},${f(y0 + 74)} ${f(x0 + s * 4)},${f(y0 + 66)} ${f(x0 - s * 1)},${f(y0 + 58)} Z" fill="#d8f0f7" opacity="${f(0.9 * e.tears)}"/>`;
    }
    if (e.kajal > 0) {
      o += `<ellipse cx="${f(ex)}" cy="${f(y0 + 2)}" rx="24" ry="9" fill="#1d1416" opacity="${f(0.35 * e.kajal)}"/>`;
      [[-12, 78, 4.2], [3, 104, 3.4], [15, 62, 2.6]].forEach(([dx, len, w]) => {
        const xa = ex + dx * s;
        o += `<path d="M${f(xa)},${f(y0)} C${f(xa + s * 4)},${f(y0 + len * 0.3)} ${f(xa - s * 5)},${f(y0 + len * 0.62)} ${f(xa + s * 2)},${f(y0 + len)}" stroke="#1b1214" stroke-opacity="${f(0.85 * e.kajal)}" stroke-width="${w}" fill="none" stroke-linecap="round"/>`;
      });
    }
    return o;
  }

  /* ---------------- HAIR ---------------- */
  function hairFemBack(p, e) {
    const d = 'M-120,-30 C-134,-150 -60,-186 4,-184 C70,-186 136,-150 120,-30 C126,50 134,150 130,250 ' +
      'C132,300 128,340 122,374 C100,384 78,371 58,380 C30,388 -30,388 -58,380 C-78,371 -100,384 -122,374 ' +
      'C-128,340 -132,300 -130,250 C-134,150 -126,50 -120,-30 Z';
    return P(d, p.hair, 3) +
      `<path d="M-96,40 C-104,140 -100,260 -92,350 M96,40 C104,140 100,260 92,350" stroke="${p.hairHi}" stroke-width="2.5" fill="none" opacity=".55"/>`;
  }
  function hairFemFront(p, e) {
    let o = '';
    // crown with side part
    o += P('M-112,10 C-124,-96 -66,-170 12,-170 C94,-170 130,-104 114,0 C110,-40 98,-68 76,-84 ' +
      'C60,-95 40,-98 26,-94 C10,-90 -14,-76 -40,-52 C-62,-32 -84,-18 -100,-6 C-106,-2 -110,4 -112,10 Z', p.hair, 3);
    o += P('M26,-94 C2,-92 -30,-70 -56,-44 C-74,-26 -92,-14 -104,-6 C-96,-30 -80,-56 -56,-74 C-30,-92 0,-100 26,-94 Z', p.hairHi, 0, 'none', 'opacity=".35"');
    o += `<path d="M24,-166 C8,-130 -26,-96 -70,-62 M36,-164 C54,-132 80,-112 104,-64 M-14,-158 C-46,-134 -80,-104 -104,-40 M30,-150 C18,-120 -10,-90 -40,-66" stroke="${p.hairHi}" stroke-width="2.4" fill="none" opacity=".6" stroke-linecap="round"/>`;
    // left lock falls in front of the shoulder
    o += P('M-110,-2 C-118,50 -116,110 -104,170 C-95,220 -88,262 -95,322 C-107,308 -123,262 -129,206 ' +
      'C-137,140 -135,60 -123,-8 Z', p.hair, 3);
    o += `<path d="M-116,40 C-122,120 -112,220 -100,300" stroke="${p.hairHi}" stroke-width="2.2" fill="none" opacity=".55"/>`;
    if (e.hairOver > 0) {
      const k = clamp(e.hairOver, 0, 1);
      const iL = lerp(-84, -4, k), iR = lerp(84, 16, k);
      o += P(`M24,-128 C${f(iL + 14)},-70 ${f(iL)},20 ${f(iL)},${f(130 + 10 * k)} C${f(iL - 30)},150 -100,152 -124,140 C-128,80 -126,10 -118,-40 C-104,-100 -50,-130 24,-128 Z`, p.hair, 3);
      o += P(`M24,-128 C${f(iR + 2)},-70 ${f(iR + 4)},20 ${f(iR)},${f(132 + 10 * k)} C${f(iR + 30)},150 100,152 121,140 C125,80 124,10 118,-40 C108,-100 80,-130 24,-128 Z`, p.hair, 3);
      o += `<path d="M${f(iL - 10)},0 C${f(iL - 12)},50 ${f(iL - 8)},90 ${f(iL - 14)},135 M${f(iR + 10)},-10 C${f(iR + 14)},40 ${f(iR + 10)},90 ${f(iR + 16)},135" stroke="${p.hairHi}" stroke-width="2.2" fill="none" opacity=".55"/>`;
    }
    if (e.mess > 0) {
      o += `<path d="M14,-92 C-14,-40 -28,20 -22,96 M30,-90 C42,-30 30,42 48,112 M-44,-80 C-62,-20 -66,40 -74,104 M60,-84 C72,-40 76,10 70,60" stroke="${p.hair}" stroke-width="2.6" fill="none" opacity="${f(0.95 * e.mess)}" stroke-linecap="round"/>`;
    }
    return o;
  }
  function hairHanging(p, e) { // hair falling straight down when leaning forward (screen-space)
    const k = clamp(e.hang, 0, 1);
    let o = '';
    const len = lerp(80, 300, k);
    o += P(`M-122,-40 C-130,40 -128,${f(120 + len * 0.5)} -120,${f(140 + len)} L-60,${f(150 + len * 0.9)} L-86,40 Z`, p.hair, 3);
    o += P(`M122,-40 C130,40 128,${f(120 + len * 0.5)} 120,${f(140 + len)} L60,${f(150 + len * 0.9)} L86,40 Z`, p.hair, 3);
    for (let i = 0; i < 9; i++) {
      const x = -118 + i * 29.5;
      o += `<path d="M${f(x)},20 C${f(x + 4)},${f(80 + len * 0.3)} ${f(x - 4)},${f(120 + len * 0.7)} ${f(x + 2)},${f(150 + len)}" stroke="${i % 2 ? p.hair : p.hairHi}" stroke-width="${i % 2 ? 5 : 2}" fill="none" opacity="${i > 2 && i < 6 ? 0.0 : 0.9}" stroke-linecap="round"/>`;
    }
    return o;
  }
  function hairVicky(p) {
    let o = '';
    // faded sides (lighter, short)
    o += `<path d="M-104,8 C-108,-40 -100,-70 -86,-90 L-70,-60 C-84,-40 -92,-20 -96,10 Z M104,8 C108,-40 100,-70 86,-90 L70,-60 C84,-40 92,-20 96,10 Z" fill="${p.hair}" opacity=".55"/>`;
    // top: volume swept to the right with a side part on the left
    o += P('M-98,-40 C-104,-104 -64,-150 -6,-156 C52,-162 98,-132 104,-62 C106,-48 104,-34 100,-24 ' +
      'C96,-52 86,-70 70,-80 C50,-92 20,-92 -8,-88 C-36,-84 -60,-76 -76,-62 C-86,-54 -94,-48 -98,-40 Z', p.hair, 3);
    o += P('M-76,-62 C-70,-112 -30,-150 26,-150 C60,-150 92,-128 100,-92 C80,-112 50,-124 18,-122 C-20,-120 -52,-96 -76,-62 Z', p.hairHi, 0, 'none', 'opacity=".4"');
    o += `<path d="M-60,-120 C-30,-140 20,-144 70,-118 M-50,-100 C-20,-118 30,-120 80,-96 M-68,-80 L-50,-96" stroke="${p.hairHi}" stroke-width="2.6" fill="none" opacity=".75" stroke-linecap="round"/>`;
    o += `<path d="M-60,-150 L-70,-70" stroke="${p.hairHi}" stroke-width="1.6" opacity=".5"/>`;
    return o;
  }
  function hairMe(p) {
    let o = P('M-106,-6 C-112,-130 112,-130 106,-6 C94,-66 -94,-66 -106,-6 Z', p.hair, 3);
    for (let i = 0; i < 15; i++) {
      const a = Math.PI * (1.02 + i * 0.96 / 14);
      const x = Math.cos(a) * 102, y = -38 + Math.sin(a) * 122;
      o += `<circle cx="${f(x)}" cy="${f(y)}" r="${i % 3 ? 21 : 24}" fill="${p.hair}" stroke="${OUT}" stroke-width="2.5"/>`;
    }
    for (let i = 0; i < 7; i++) {
      const x = -66 + i * 22, y = -128 + Math.abs(i - 3) * 9;
      o += `<circle cx="${f(x)}" cy="${f(y)}" r="20" fill="${p.hair}" stroke="${OUT}" stroke-width="2.5"/>`;
    }
    o += `<path d="M-60,-140 c6,-8 14,-8 18,0 M-10,-150 c6,-8 14,-8 18,0 M40,-140 c6,-8 14,-8 18,0 M-90,-100 c6,-8 14,-8 18,0 M76,-102 c6,-8 14,-8 18,0" stroke="${p.hairHi}" stroke-width="2.4" fill="none" stroke-linecap="round"/>`;
    return o;
  }

  /* ---------------- HEAD ---------------- */
  // returns { back, front } — back goes behind the body (long hair), front is the face.
  function head(p, ex) {
    const e = Object.assign({}, EXPR, ex);
    if (p.creepy) e.creepy = e.creepy || 0;
    const id = uid('h');
    const py = e.pitch * 16;
    let back = '', front = '';
    if (p.sex === 'f') back += hairFemBack(p, e);
    // ears
    const earL = p.sex === 'f' ? '' : P('M-92,-22 C-116,-30 -122,20 -96,36', p.skin, 3);
    const earR = P('M92,-22 C116,-30 122,20 96,36', p.skin, 3) +
      `<path d="M98,-10 C110,-6 108,16 99,20" fill="none" stroke="${OUT}" stroke-width="2" opacity=".6"/>`;
    front += earL + earR;
    if (p.sex === 'f') front += `<circle cx="104" cy="44" r="12" fill="none" stroke="${p.gold}" stroke-width="3.2"/>`;
    // face
    front += `<clipPath id="${id}c"><path d="${FACE_D}"/></clipPath>`;
    front += `<path d="${FACE_D}" fill="${p.skin}" stroke="${OUT}" stroke-width="3.4"/>`;
    front += `<g clip-path="url(#${id}c)">` +
      `<path d="M38,-120 C112,-84 112,60 58,128 L130,128 L130,-120 Z" fill="${p.shade}" opacity=".38"/>` +
      `<ellipse cx="-58" cy="${f(28 + py)}" rx="22" ry="12" fill="#fff" opacity=".07"/>` +
      (p.stubble ? `<path d="M-96,22 C-92,72 -60,120 0,126 C60,120 92,72 96,22 C80,58 52,74 32,72 C14,98 -14,98 -32,72 C-52,74 -80,58 -96,22 Z" fill="#1d1411" opacity=".26"/>` +
        `<path d="M-32,${f(74 + py)} C-14,${f(66 + py)} 14,${f(66 + py)} 32,${f(74 + py)} C18,${f(80 + py)} -18,${f(80 + py)} -32,${f(74 + py)} Z" fill="#1d1411" opacity=".3"/>` : '') +
      (e.creepy ? `<ellipse cx="-40" cy="${f(22 + py)}" rx="30" ry="12" fill="#2b1d1d" opacity=".35"/><ellipse cx="40" cy="${f(22 + py)}" rx="30" ry="12" fill="#2b1d1d" opacity=".35"/>` : '') +
      (e.glow > 0 ? `<radialGradient id="${id}g"><stop offset="0" stop-color="${e.glowCol}" stop-opacity="1"/><stop offset="1" stop-color="${e.glowCol}" stop-opacity="0"/></radialGradient>` +
        `<circle cx="${e.glowX}" cy="${e.glowY}" r="170" fill="url(#${id}g)" opacity="${f(e.glow)}" style="mix-blend-mode:screen"/>` : '') +
      `</g>`;
    if (p.makeup && e.blush > 0) {
      front += `<ellipse cx="-60" cy="${f(46 + py)}" rx="21" ry="11" fill="#c94f55" opacity="${f(0.3 * e.blush)}"/>` +
        `<ellipse cx="60" cy="${f(46 + py)}" rx="21" ry="11" fill="#c94f55" opacity="${f(0.3 * e.blush)}"/>`;
    }
    if (p.beard) {
      front += `<path d="M-98,10 C-96,82 -58,134 0,138 C58,134 96,82 98,10 C92,46 76,66 56,70 C40,96 18,106 0,106 C-18,106 -40,96 -56,70 C-76,66 -92,46 -98,10 Z" fill="${p.hair}" opacity=".88"/>` +
        `<path d="M-34,${f(72 + py)} C-18,${f(63 + py)} 18,${f(63 + py)} 34,${f(72 + py)} C20,${f(79 + py)} -20,${f(79 + py)} -34,${f(72 + py)} Z" fill="${p.hair}" opacity=".9"/>`;
    }
    front += eye(-1, p, e, id) + eye(1, p, e, id);
    front += brow(-1, p, e) + brow(1, p, e);
    // nose
    front += `<path d="M-2,${f(10 + py)} C-5,${f(26 + py)} 2,${f(40 + py)} 7,${f(47 + py)} C4,${f(53 + py)} -5,${f(54 + py)} -10,${f(50 + py)}" fill="none" stroke="${OUT}" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>`;
    if (p.sex === 'f') front += `<circle cx="-9" cy="${f(47 + py)}" r="2.6" fill="#f2ead8" stroke="${OUT}" stroke-width="1"/>`;
    front += mouth(p, e);
    front += tears(-1, e) + tears(1, e);
    // hair on top of face
    if (p.sex === 'f') front += hairFemFront(p, e);
    else if (p.curly) front += hairMe(p);
    else front += hairVicky(p);
    if (e.hang > 0) front += hairHanging(p, e);
    return { back, front };
  }

  /* ---------------- HANDS ---------------- */
  // wrist at origin, fingers toward -y, palm facing the viewer, thumb toward +x.
  function hand(p, o) {
    o = Object.assign({ x: 0, y: 0, rot: 0, scale: 1, pose: 'relaxed', flip: false, bracelet: null, thumbOver: false }, o);
    const sk = p.skin;
    const base = [[-22, 56, -7, 14], [-8, 68, -2, 15], [7, 72, 2, 15.5], [21, 64, 6, 15]];
    const mod = {
      open: { len: 1.04, spread: 1.7, curl: 0 }, relaxed: { len: 0.88, spread: 1, curl: 0.25 },
      grip: { len: 0.5, spread: 0.6, curl: 0.7 }, fist: { len: 0.34, spread: 0.3, curl: 1 },
      point: { len: 1, spread: 1, curl: 0 }, claw: { len: 0.82, spread: 1.6, curl: 0.45 },
    }[o.pose] || { len: 1, spread: 1, curl: 0 };
    let outl = '', fill = '', tips = '';
    const fingers = base.map(([bx, len, ang, w], i) => {
      let ln = len * mod.len, a = ang * mod.spread;
      if (o.pose === 'point') ln = i === 3 ? len * 1.05 : len * 0.34;
      const by = -62;
      const tx = bx + Math.sin(a * R) * ln, ty = by - Math.cos(a * R) * ln;
      return { bx, by, tx, ty, w, a, ln };
    });
    const thumb = (() => {
      const bx = 25, by = -24, a = o.pose === 'fist' || o.pose === 'grip' ? 22 : 46, ln = o.pose === 'fist' ? 34 : 44;
      return { bx, by, tx: bx + Math.sin(a * R) * ln, ty: by - Math.cos(a * R) * ln, w: 17, a, ln };
    })();
    const palm = 'M-23,2 C-32,-18 -35,-46 -31,-66 C-20,-72 20,-72 31,-66 C36,-46 34,-18 25,2 Z';
    for (const g of [...fingers, thumb]) outl += L(g.bx, g.by, g.tx, g.ty, g.w + 5, OUT);
    fill += `<path d="${palm}" fill="${sk}" stroke="${OUT}" stroke-width="3" stroke-linejoin="round"/>`;
    for (const g of fingers) fill += L(g.bx, g.by, g.tx, g.ty, g.w, sk);
    fill += L(thumb.bx, thumb.by, thumb.tx, thumb.ty, thumb.w, sk);
    if (mod.curl > 0.5) { // knuckle lines
      for (const g of fingers) tips += L(g.tx - 5, g.ty + 4, g.tx + 5, g.ty + 4, 1.8, OUT, 'opacity=".5"');
    }
    const nails = p.nails;
    if (nails && mod.curl < 0.9) {
      for (const g of [...fingers, thumb]) {
        const long = p.longNails ? 1 : 0;
        const nx = g.tx + Math.sin(g.a * R) * (long ? 3 : -2), ny = g.ty - Math.cos(g.a * R) * (long ? 3 : -2);
        if (long) {
          tips += `<path d="M${f(-g.w * 0.36)},0 L0,${f(-17)} L${f(g.w * 0.36)},0 Z" fill="${nails}" stroke="${OUT}" stroke-width="1.4" transform="translate(${f(nx)},${f(ny)}) rotate(${f(g.a)})"/>`;
        } else {
          tips += `<ellipse cx="0" cy="0" rx="${f(g.w * 0.3)}" ry="5.5" fill="${nails}" stroke="${OUT}" stroke-width="1.1" transform="translate(${f(nx)},${f(ny)}) rotate(${f(g.a)})"/>`;
        }
      }
    }
    // palm crease
    tips += `<path d="M-18,-40 C-6,-30 8,-34 20,-48" fill="none" stroke="${OUT}" stroke-width="1.6" opacity=".35"/>`;
    let br = '';
    if (o.bracelet === 'gold') br = `<path d="M-28,10 C-10,18 10,18 28,10 L28,2 C10,10 -10,10 -28,2 Z" fill="${p.gold || '#d9b56b'}" stroke="${OUT}" stroke-width="1.8"/>`;
    if (o.bracelet === 'steel') br = `<path d="M-30,14 C-10,22 10,22 30,14 L30,2 C10,10 -10,10 -30,2 Z" fill="${p.steel || '#b9bec6'}" stroke="${OUT}" stroke-width="2"/>`;
    const sx = o.flip ? -1 : 1;
    return `<g transform="translate(${f(o.x)},${f(o.y)}) rotate(${f(o.rot)}) scale(${f(o.scale * sx)},${f(o.scale)})">${outl}${fill}${tips}${br}</g>`;
  }

  /* ---------------- LIMBS ---------------- */
  function limb(x0, y0, a1, l1, a2, l2) {
    const x1 = x0 + Math.sin(a1 * R) * l1, y1 = y0 + Math.cos(a1 * R) * l1;
    const x2 = x1 + Math.sin((a1 + a2) * R) * l2, y2 = y1 + Math.cos((a1 + a2) * R) * l2;
    return { x1, y1, x2, y2, dir: a1 + a2 };
  }
  // tapered capsule between two points (w1 at start, w2 at end)
  function capsule(x1, y1, w1, x2, y2, w2) {
    const dx = x2 - x1, dy = y2 - y1, len = Math.hypot(dx, dy) || 1;
    const nx = -dy / len, ny = dx / len, r1 = w1 / 2, r2 = w2 / 2;
    return `M${f(x1 + nx * r1)},${f(y1 + ny * r1)} L${f(x2 + nx * r2)},${f(y2 + ny * r2)} ` +
      `A${f(r2)},${f(r2)} 0 0 0 ${f(x2 - nx * r2)},${f(y2 - ny * r2)} L${f(x1 - nx * r1)},${f(y1 - ny * r1)} ` +
      `A${f(r1)},${f(r1)} 0 0 0 ${f(x1 + nx * r1)},${f(y1 + ny * r1)} Z`;
  }
  const CAP = (x1, y1, w1, x2, y2, w2, fill, sw = 0, extra = '') =>
    `<path d="${capsule(x1, y1, w1, x2, y2, w2)}" fill="${fill}" ${sw ? `stroke="${OUT}" stroke-width="${sw}"` : ''} stroke-linejoin="round" ${extra}/>`;
  // draws an arm; returns { svg, wrist:{x,y}, dir }
  function arm(p, side, a1, a2, opt = {}) {
    const fem = p.sex === 'f';
    const sx = fem ? 118 : 138, sy = fem ? 44 : 50;
    const l1 = fem ? 150 : 166, l2 = fem ? 138 : 150;
    const w1 = fem ? 44 : 56, w2 = fem ? 36 : 46;
    const g = limb(side * sx, sy, a1, l1, a2, l2);
    const sleeve = fem ? p.top : (p.jacket || p.hoodie);
    const sleeveLo = fem ? p.topLo : (p.jacketLo || p.hoodieLo);
    let s = '';
    const ax = side * sx;
    s += CAP(ax, sy, w1 + 6, g.x1, g.y1, w2 + 8, OUT) + CAP(g.x1, g.y1, w2 + 8, g.x2, g.y2, w2 * 0.82 + 6, OUT);
    if (fem) { // 3/4 sleeve: sleeve covers upper arm and the first third of the forearm
      const mx = lerp(g.x1, g.x2, 0.4), my = lerp(g.y1, g.y2, 0.4);
      s += CAP(g.x1, g.y1, w2 + 2, g.x2, g.y2, w2 * 0.82, p.skin);
      s += CAP(ax, sy, w1, g.x1, g.y1, w2 + 2, sleeve) + CAP(g.x1, g.y1, w2 + 2, mx, my, w2 + 3, sleeve);
      const nxp = -(g.y2 - g.y1), nyp = g.x2 - g.x1, nl = Math.hypot(nxp, nyp) || 1;
      s += L(mx + nxp / nl * (w2 / 2 + 2), my + nyp / nl * (w2 / 2 + 2), mx - nxp / nl * (w2 / 2 + 2), my - nyp / nl * (w2 / 2 + 2), 3, OUT);
      s += CAP(ax, sy, w1 * 0.3, g.x1, g.y1, w2 * 0.25, sleeveLo, 0, 'opacity=".45"');
    } else {
      s += CAP(ax, sy, w1, g.x1, g.y1, w2 + 2, sleeve) + CAP(g.x1, g.y1, w2 + 2, g.x2, g.y2, w2 * 0.86, sleeve);
      const cx = lerp(g.x1, g.x2, 0.86), cy = lerp(g.y1, g.y2, 0.86);
      s += CAP(cx, cy, w2 * 0.9, g.x2, g.y2, w2 * 0.86, sleeveLo, 2);
    }
    const handSvg = opt.noHand ? '' : hand(p, {
      x: g.x2, y: g.y2, rot: 180 - g.dir, scale: opt.handScale || (fem ? 0.78 : 0.9),
      pose: opt.pose || 'relaxed', flip: side > 0 ? !opt.flip : !!opt.flip, bracelet: opt.bracelet,
    });
    return { svg: s + handSvg, wrist: { x: g.x2, y: g.y2 }, dir: g.dir };
  }

  /* ---------------- TORSOS ---------------- */
  function torsoFem(p, backView) {
    const d = 'M-32,-4 C-66,0 -110,8 -126,30 C-138,46 -140,90 -134,140 C-128,190 -112,232 -110,262 ' +
      'C-112,290 -118,312 -122,336 L122,336 C118,312 112,290 110,262 C112,232 128,190 134,140 ' +
      'C140,90 138,46 126,30 C110,8 66,0 32,-4 C20,16 -20,16 -32,-4 Z';
    const dBack = 'M-32,-4 C-66,0 -110,8 -126,30 C-138,46 -140,90 -134,140 C-128,190 -112,232 -110,262 ' +
      'C-112,290 -118,312 -122,336 L122,336 C118,312 112,290 110,262 C112,232 128,190 134,140 ' +
      'C140,90 138,46 126,30 C110,8 66,0 32,-4 C20,-8 -20,-8 -32,-4 Z';
    let s = P(backView ? dBack : d, p.top, 3.2);
    s += `<path d="M70,20 C118,40 128,120 116,240 L110,262 C100,200 102,110 70,20 Z" fill="${p.topLo}" opacity=".7"/>`;
    s += `<path d="M-96,40 C-110,90 -112,150 -104,210" stroke="${p.topHi}" stroke-width="6" fill="none" opacity=".45" stroke-linecap="round"/>`;
    // ribbed texture
    for (let x = -90; x <= 90; x += 26) s += L(x, 60, x * 1.05, 250, 1.4, p.topLo, 'opacity=".45"');
    // jeans waist (high-waisted)
    s += P('M-112,282 C-60,292 60,292 112,282 L122,336 L-122,336 Z', p.pants, 3);
    s += `<path d="M-112,296 C-60,306 60,306 112,296" stroke="${p.pantsLo}" stroke-width="3" fill="none"/>`;
    if (!backView) {
      s += `<circle cx="0" cy="310" r="5" fill="#c9b07a" stroke="${OUT}" stroke-width="1.5"/>`;
      s += `<path d="M-30,-2 C-18,40 18,40 30,-2" fill="none" stroke="${p.gold}" stroke-width="2"/><circle cx="0" cy="36" r="5" fill="${p.gold}" stroke="${OUT}" stroke-width="1.4"/>`;
      // sling-bag strap
      s += `<path d="M96,8 C60,100 -20,210 -92,290" stroke="${p.strap}" stroke-width="9" fill="none" stroke-linecap="round"/>`;
    } else {
      s += `<path d="M-96,8 C-60,100 20,210 92,290" stroke="${p.strap}" stroke-width="9" fill="none" stroke-linecap="round"/>`;
    }
    return s;
  }
  function torsoVicky(p) {
    const d = 'M-34,-6 C-72,0 -128,10 -146,36 C-158,56 -158,110 -152,160 L-140,340 L140,340 L152,160 ' +
      'C158,110 158,56 146,36 C128,10 72,0 34,-6 C22,14 -22,14 -34,-6 Z';
    let s = P(d, p.jacket, 3.2);
    s += P('M-40,-4 C-20,20 20,20 40,-4 L64,340 L-64,340 Z', p.tee, 2.6);
    s += `<path d="M30,110 C40,180 46,260 52,340 L64,340 Z" fill="${p.teeLo}" opacity=".6"/>`;
    s += P('M-40,-4 C-50,40 -58,120 -64,200 L-64,340 L-86,340 C-84,200 -80,90 -66,10 Z', p.jacketLo, 2.4);
    s += P('M40,-4 C50,40 58,120 64,200 L64,340 L86,340 C84,200 80,90 66,10 Z', p.jacketLo, 2.4);
    s += `<path d="M-40,-6 C-30,-16 30,-16 40,-6" stroke="${p.jacketHi}" stroke-width="9" fill="none" stroke-linecap="round"/>`;
    s += `<path d="M-120,60 C-130,140 -130,240 -124,330" stroke="${p.jacketHi}" stroke-width="7" fill="none" opacity=".4" stroke-linecap="round"/>`;
    s += `<path d="M-26,-2 C-18,52 18,52 26,-2" fill="none" stroke="${p.chain}" stroke-width="3"/>`;
    return s;
  }
  function torsoMe(p) {
    const d = 'M-34,-6 C-72,0 -126,10 -144,36 C-156,56 -156,110 -150,160 L-138,340 L138,340 L150,160 ' +
      'C156,110 156,56 144,36 C126,10 72,0 34,-6 C22,14 -22,14 -34,-6 Z';
    let s = P('M-78,-28 C-60,-48 60,-48 78,-28 C86,0 60,22 0,24 C-60,22 -86,0 -78,-28 Z', p.hoodieLo, 3);
    s += P(d, p.hoodie, 3.2);
    s += `<path d="M60,20 C120,40 140,120 130,240 L120,330 C100,220 104,110 60,20 Z" fill="${p.hoodieLo}" opacity=".6"/>`;
    s += L(-16, 10, -20, 120, 3, '#d8d4cc') + L(16, 10, 20, 120, 3, '#d8d4cc');
    s += L(-20, 118, -20, 128, 5, '#9aa0a8') + L(20, 118, 20, 128, 5, '#9aa0a8');
    return s;
  }
  function neck(p) {
    return P('M-24,-62 L-27,10 C-10,18 10,18 27,10 L24,-62 Z', p.skin, 3) +
      `<path d="M-24,-56 C-10,-40 10,-40 24,-56 L24,-34 C10,-24 -10,-24 -24,-34 Z" fill="${p.shade}" opacity=".55"/>`;
  }

  /* ---------------- LEGS ---------------- */
  function legs(p, phase, mode) {
    // mode: 'stand' | 'walk' | 'walkBack'  (front/back views: legs lift alternately)
    const hipX = 50, hipY = 330, l1 = 290, l2 = 285;
    const walking = mode !== 'stand';
    let s = '';
    const leg = (side, lift) => {
      const k = walking ? lift : 0; // 0..1 knee lift (foreshortens the leg)
      const x0 = side * hipX, y0 = hipY;
      const x1 = side * (hipX + 4), y1 = hipY + l1 * (1 - 0.1 * k);
      const x2 = side * (hipX + 8), y2 = y1 + l2 * (1 - 0.22 * k);
      let o = CAP(x0, y0, 84, x1, y1, 66, OUT) + CAP(x1, y1, 66, x2, y2, 56, OUT);
      o += CAP(x0, y0, 78, x1, y1, 60, p.pants) + CAP(x1, y1, 60, x2, y2, 50, p.pants);
      o += L(x0 + side * 20, y0 + 40, x1 + side * 16, y1 - 10, 5, p.pantsLo, 'opacity=".6"');
      o += L(x1 + side * 14, y1 + 10, x2 + side * 12, y2 - 24, 5, p.pantsLo, 'opacity=".6"');
      o += L(x0 - side * 14, y0 + 60, x1 - side * 12, y1 - 20, 4, p.pantsHi || p.pantsLo, 'opacity=".35"');
      // sneaker (heel toward camera when seen from behind)
      const back = mode === 'walkBack';
      o += `<g transform="translate(${f(x2)},${f(y2 - 6)})">` +
        (back ? P('M-30,-4 C-32,22 -24,34 0,34 C24,34 32,22 30,-4 C20,-12 -20,-12 -30,-4 Z', p.shoes, 3) +
          `<path d="M-28,24 C-10,30 10,30 28,24" stroke="${OUT}" stroke-width="2" fill="none" opacity=".5"/>`
          : P('M-32,-6 C-36,20 -30,36 0,38 C30,36 36,20 32,-6 C20,-14 -20,-14 -32,-6 Z', p.shoes, 3) +
          `<path d="M-22,6 L22,6 M-24,16 L24,16" stroke="${OUT}" stroke-width="1.8" opacity=".45"/>`) +
        `</g>`;
      return o;
    };
    const sw = Math.sin(phase);
    const liftL = Math.max(0, sw), liftR = Math.max(0, -sw);
    s += leg(-1, liftL) + leg(1, liftR);
    return s;
  }

  function legsSit(p) {
    // thighs come toward the camera, knees at the seat edge, shins drop into the footwell
    let o = '';
    for (const side of [-1, 1]) {
      const x0 = side * 54, y0 = 318, x1 = side * 72, y1 = 505, x2 = side * 78, y2 = 860;
      o += CAP(x1, y1, 70, x2, y2, 56, OUT) + CAP(x1, y1, 64, x2, y2, 50, p.pants || p.pantsLo);
      o += `<path d="${capsule(x1, y1, 64, x2, y2, 50)}" fill="#020607" opacity=".8"/>`;
      o += CAP(x0, y0, 100, x1, y1, 84, OUT) + CAP(x0, y0, 94, x1, y1, 78, p.pants);
      o += L(x0 + side * 22, y0 + 30, x1 + side * 20, y1 - 10, 5, p.pantsLo || OUT, 'opacity=".6"');
      o += `<ellipse cx="${x1}" cy="${y1 - 6}" rx="34" ry="22" fill="${p.pantsHi || p.pants}" opacity=".35"/>`;
    }
    return o;
  }

  /* ---------------- FIGURE ---------------- */
  // st: { pose, t, head:{expr}, tilt, headDX, headDY, armL:{a1,a2,pose}, armR:{...} }
  function figure(name, st = {}) {
    const p = PAL[name];
    const fem = p.sex === 'f';
    const pose = st.pose || 'sit';
    const t = st.t || 0;
    const tilt = st.tilt || 0;
    const hdx = st.headDX || 0, hdy = st.headDY || 0;
    const hx = 0 + hdx, hy = -166 + hdy;
    const bob = (pose === 'walk' || pose === 'walkBack') ? -Math.abs(Math.cos(t * 6.2)) * 10 : 0;
    const headT = `translate(${f(hx)},${f(hy)}) rotate(${f(tilt)})`;
    const H = (pose === 'walkBack') ? null : head(p, st.head || {});
    let s = '';
    // back hair
    if (pose === 'walkBack') {
      s += `<g transform="${headT}">${fem ? hairFemBack(p, {}) : ''}</g>`;
    } else if (H.back) {
      s += `<g transform="${headT}">${H.back}</g>`;
    }
    const phase = t * 6.2;
    if (pose === 'stand' || pose === 'walk' || pose === 'walkBack' || pose === 'wave') {
      s += legs(p, phase, pose === 'walkBack' ? 'walkBack' : (pose === 'walk' ? 'walk' : 'stand'));
    }
    s += neck(p);
    if (fem) s += torsoFem(p, pose === 'walkBack');
    else if (p.curly) s += torsoMe(p);
    else s += torsoVicky(p);
    if (pose === 'sit' || pose === 'hug' || pose === 'phone') s += legsSit(p);

    // arms
    let arms = '';
    const brL = fem ? 'gold' : (p.stubble ? 'steel' : null);
    if (pose === 'sit' || pose === 'bust') {
      if (pose === 'sit') {
        arms += arm(p, -1, -4, 25, { pose: 'relaxed', bracelet: null }).svg;
        arms += arm(p, 1, 4, -25, { pose: 'relaxed', bracelet: brL }).svg;
      }
    } else if (pose === 'hug') {
      const tr = Math.sin(t * 38) * 1.6;
      arms += arm(p, -1, -12 + tr, 118, { pose: 'claw', handScale: 0.8 }).svg;
      arms += arm(p, 1, 10 - tr, -112, { pose: 'claw', handScale: 0.8, bracelet: brL }).svg;
    } else if (pose === 'wave') {
      const w = Math.sin(t * 11) * 16;
      arms += arm(p, -1, -158, -14 + w, { pose: 'open', handScale: 0.95 }).svg;
      arms += arm(p, 1, 158, 14 - w, { pose: 'open', handScale: 0.95, bracelet: brL }).svg;
    } else if (pose === 'walk' || pose === 'walkBack' || pose === 'stand') {
      const sw = pose === 'stand' ? 0 : Math.sin(phase) * 14;
      arms += arm(p, -1, -10 - sw, 10, { pose: 'relaxed', handScale: 0.85 }).svg;
      arms += arm(p, 1, 10 + sw, -10, { pose: 'relaxed', handScale: 0.85, bracelet: brL }).svg;
    } else if (pose === 'phone') {
      arms += arm(p, 1, 8, -30, { pose: 'relaxed', bracelet: null }).svg;
    }
    s += arms;
    // head (front)
    if (pose === 'walkBack') {
      s += `<g transform="${headT}">${fem ? P('M-118,-20 C-130,-150 130,-150 118,-20 C122,60 126,160 120,260 C80,276 -80,276 -120,260 C-126,160 -122,60 -118,-20 Z', p.hair, 3) +
        `<path d="M-60,-120 C-80,0 -76,140 -70,250 M0,-140 C-6,20 4,160 0,262 M60,-120 C76,0 78,140 72,250" stroke="${p.hairHi}" stroke-width="2.5" fill="none" opacity=".6"/>` : ''}</g>`;
    } else {
      s += `<g transform="${headT}">${H.front}</g>`;
    }
    if (pose === 'phone') s += phoneInHand(p, st);
    return bob ? `<g transform="translate(0,${f(bob)})">${s}</g>` : s;
  }

  // Vicky holding his phone up, screen toward camera
  function phoneInHand(p, st) {
    const g = limb(-138, 50, 10, 166, 128, 150);
    let s = CAP(-138, 50, 62, g.x1, g.y1, 54, OUT) + CAP(g.x1, g.y1, 54, g.x2, g.y2, 46, OUT);
    s += CAP(-138, 50, 56, g.x1, g.y1, 48, p.jacket || p.hoodie) + CAP(g.x1, g.y1, 48, g.x2, g.y2, 40, p.jacket || p.hoodie);
    const px = g.x2 + 34, py = g.y2 - 62;
    s += hand(p, { x: g.x2, y: g.y2, rot: 180 - g.dir, scale: 0.95, pose: 'grip', flip: true, bracelet: p.stubble ? 'steel' : null });
    s += `<g transform="translate(${f(px)},${f(py)}) rotate(-10) scale(0.6)">${phone(st.phone || { screen: 'call' })}</g>`;
    // thumb over the phone edge
    s += L(g.x2 + 14, g.y2 - 40, g.x2 + 30, g.y2 - 70, 21, OUT) + L(g.x2 + 14, g.y2 - 40, g.x2 + 30, g.y2 - 70, 16, p.skin);
    return s;
  }

  /* ---------------- PROPS ---------------- */
  function heart(x, y, sz, col) {
    return `<path d="M${x},${y + sz * 0.3} C${x},${y - sz * 0.2} ${x - sz * 0.6},${y - sz * 0.25} ${x - sz * 0.6},${y + sz * 0.15} C${x - sz * 0.6},${y + sz * 0.45} ${x - sz * 0.2},${y + sz * 0.62} ${x},${y + sz * 0.85} C${x + sz * 0.2},${y + sz * 0.62} ${x + sz * 0.6},${y + sz * 0.45} ${x + sz * 0.6},${y + sz * 0.15} C${x + sz * 0.6},${y - sz * 0.25} ${x},${y - sz * 0.2} ${x},${y + sz * 0.3} Z" fill="${col}"/>`;
  }
  function handset(x, y, sz, col, rot = 0) {
    return `<g transform="translate(${x},${y}) rotate(${rot}) scale(${sz / 24})"><path d="M-9,-9 C-12,-6 -12,-2 -9,2 C-5,8 2,13 7,15 C10,16 13,15 14,12 L15,9 C15,8 14,7 13,7 L8,5 C7,5 6,5 5,6 L4,8 C0,6 -3,3 -5,-1 L-3,-2 C-2,-3 -2,-4 -2,-5 L-4,-10 C-4,-11 -5,-12 -6,-12 Z" fill="${col}"/></g>`;
  }
  // phone centred at (0,0), 150x310 units.
  function phone(o = {}) {
    o = Object.assign({ screen: 'call', name: 'Pooja', time: '00:41', status: 'calling…', clock: '12:47', battery: 31, wave: 0, t: 0, creepyAvatar: 0, lit: 1 }, o);
    const id = uid('ph');
    const W = 150, H = 310, r = 24;
    let s = `<rect x="${-W / 2 - 6}" y="${-H / 2 - 6}" width="${W + 12}" height="${H + 12}" rx="${r + 5}" fill="#0c0d10" stroke="${OUT}" stroke-width="3"/>`;
    s += `<clipPath id="${id}s"><rect x="${-W / 2}" y="${-H / 2}" width="${W}" height="${H}" rx="${r}"/></clipPath>`;
    s += `<linearGradient id="${id}bg" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#27435a"/><stop offset="1" stop-color="#0a1219"/></linearGradient>`;
    s += `<g clip-path="url(#${id}s)">`;
    const font = 'font-family="Inter, DejaVu Sans, sans-serif"';
    if (o.screen === 'off') {
      s += `<rect x="${-W / 2}" y="${-H / 2}" width="${W}" height="${H}" fill="#07080a"/>`;
      s += `<path d="M${-W / 2},${-H * 0.1} L${W / 2},${-H * 0.42} L${W / 2},${-H * 0.3} L${-W / 2},${H * 0.02} Z" fill="#fff" opacity=".06"/>`;
    } else if (o.screen === 'lock') {
      s += `<rect x="${-W / 2}" y="${-H / 2}" width="${W}" height="${H}" fill="url(#${id}bg)" opacity="${o.lit}"/>`;
      s += `<g opacity="${o.lit}"><text x="0" y="${-H * 0.2}" text-anchor="middle" ${font} font-size="44" font-weight="700" fill="#fff">${o.clock}</text>`;
      s += `<text x="0" y="${-H * 0.2 + 22}" text-anchor="middle" ${font} font-size="11" fill="#cfe3f0">Thu, 3 December</text>`;
      s += `<g transform="translate(0,${H * 0.22})"><circle r="26" fill="none" stroke="#3a5466" stroke-width="5"/><circle r="26" fill="none" stroke="#6fe08d" stroke-width="5" stroke-dasharray="${f(163 * o.battery / 100)} 200" transform="rotate(-90)"/>` +
        `<path d="M2,-12 L-7,2 L-1,2 L-3,13 L7,-2 L1,-2 Z" fill="#6fe08d"/></g>`;
      s += `<text x="0" y="${H * 0.22 + 44}" text-anchor="middle" ${font} font-size="12" fill="#cfe3f0">Charging · ${o.battery}%</text></g>`;
    } else {
      s += `<rect x="${-W / 2}" y="${-H / 2}" width="${W}" height="${H}" fill="url(#${id}bg)"/>`;
      s += `<text x="${-W / 2 + 14}" y="${-H / 2 + 18}" ${font} font-size="10" font-weight="600" fill="#e8f2f8">${o.clock}</text>`;
      s += `<rect x="${W / 2 - 30}" y="${-H / 2 + 10}" width="18" height="9" rx="2" fill="none" stroke="#e8f2f8" stroke-width="1.4"/><rect x="${W / 2 - 28}" y="${-H / 2 + 12}" width="9" height="5" fill="#e8f2f8"/>`;
      // avatar
      const ay = -H * 0.2;
      s += `<clipPath id="${id}a"><circle cx="0" cy="${ay}" r="38"/></clipPath><circle cx="0" cy="${ay}" r="40" fill="#e9d9c8"/>`;
      const av = head(o.creepyAvatar > 0.5 ? PAL.fake : PAL.pooja, o.creepyAvatar > 0.5
        ? { mouth: 'grin', mo: o.creepyAvatar, creepy: 1, brow: 'creepy', eyeScale: 1.05 }
        : { mouth: 'smile', blush: 1.2 });
      s += `<g clip-path="url(#${id}a)"><rect x="-40" y="${ay - 40}" width="80" height="80" fill="#7a96a8"/><g transform="translate(0,${ay + 12}) scale(0.24)">${av.back}${av.front}</g></g>`;
      s += `<text x="-8" y="${-H * 0.2 + 66}" text-anchor="middle" ${font} font-size="21" font-weight="700" fill="#fff">${o.name}</text>`;
      s += heart(36, -H * 0.2 + 51, 15, '#ff3b5c');
      const status = o.screen === 'callActive' ? o.time : o.status;
      s += `<text x="0" y="${-H * 0.2 + 86}" text-anchor="middle" ${font} font-size="12" fill="#a9c4d4">${status}</text>`;
      if (o.screen === 'callActive') {
        // voice waveform
        for (let i = 0; i < 15; i++) {
          const hgt = 4 + o.wave * 30 * Math.abs(Math.sin(o.t * 9 + i * 1.7)) * (1 - Math.abs(i - 7) / 9);
          s += `<rect x="${-42 + i * 6}" y="${f(H * 0.14 - hgt / 2)}" width="3.4" height="${f(hgt)}" rx="1.7" fill="#7fe0ff"/>`;
        }
        const btn = (x, y, on, lbl) => `<circle cx="${x}" cy="${y}" r="15" fill="${on ? '#f2f7fa' : '#ffffff22'}"/><text x="${x}" y="${y + 27}" text-anchor="middle" ${font} font-size="8" fill="#cfe3f0">${lbl}</text>`;
        s += btn(-40, H * 0.26, false, 'mute') + btn(0, H * 0.26, true, 'speaker') + btn(40, H * 0.26, false, 'add');
        s += `<path d="M-6,${H * 0.26 - 4} L-2,${H * 0.26 - 4} L4,${H * 0.26 - 9} L4,${H * 0.26 + 9} L-2,${H * 0.26 + 4} L-6,${H * 0.26 + 4} Z" fill="#1b2b38"/>`;
        s += `<circle cx="0" cy="${H * 0.41}" r="19" fill="#ff3b30"/>` + handset(0, H * 0.41, 22, '#fff', 135);
      } else {
        s += `<circle cx="-38" cy="${H * 0.36}" r="19" fill="#ff3b30"/>` + handset(-38, H * 0.36, 22, '#fff', 135);
        s += `<circle cx="38" cy="${H * 0.36}" r="19" fill="#34c759"/>` + handset(38, H * 0.36, 22, '#fff', 0);
        s += `<text x="-38" y="${H * 0.36 + 32}" text-anchor="middle" ${font} font-size="8" fill="#cfe3f0">Decline</text><text x="38" y="${H * 0.36 + 32}" text-anchor="middle" ${font} font-size="8" fill="#cfe3f0">Accept</text>`;
      }
    }
    s += `</g>`;
    s += `<rect x="-22" y="${-H / 2 + 6}" width="44" height="11" rx="5.5" fill="#050506"/>`;
    return s;
  }

  // phone lying in the console tray with charging cable going up-left to the port
  function phoneCharging(o = {}) {
    o = Object.assign({ screen: 'off', cable: true, lit: 1, battery: 31, clock: '12:47' }, o);
    let s = '';
    if (o.cable) {
      s += `<path d="M0,170 C0,240 -40,290 -130,330" stroke="${OUT}" stroke-width="16" fill="none" stroke-linecap="round"/>`;
      s += `<path d="M0,170 C0,240 -40,290 -130,330" stroke="#e9e6df" stroke-width="10" fill="none" stroke-linecap="round"/>`;
      s += `<rect x="-14" y="150" width="28" height="34" rx="6" fill="#e9e6df" stroke="${OUT}" stroke-width="3"/>`;
    }
    s += phone({ screen: o.screen, lit: o.lit, battery: o.battery, clock: o.clock });
    return s;
  }

  // steering wheel for an Indian right-hand-drive car, hands at 10 and 2
  function wheel(rot = 0, p = PAL.me) {
    let s = `<g transform="rotate(${f(rot)})">`;
    s += `<circle r="232" fill="none" stroke="${OUT}" stroke-width="50"/><circle r="232" fill="none" stroke="#1b1e23" stroke-width="42"/>`;
    s += `<path d="M-200,-118 A232,232 0 0 1 200,-118" fill="none" stroke="#3a3f47" stroke-width="8" stroke-linecap="round" opacity=".8"/>`;
    s += P('M-220,10 C-150,30 -90,40 -60,40 L60,40 C90,40 150,30 220,10 L220,50 C150,70 90,80 60,80 L-60,80 C-90,80 -150,70 -220,50 Z', '#1b1e23', 4);
    s += P('M-40,60 L40,60 L30,220 L-30,220 Z', '#1b1e23', 4);
    s += `<circle r="74" fill="#22262c" stroke="${OUT}" stroke-width="5"/><circle r="50" fill="#2c3139" stroke="${OUT}" stroke-width="3"/></g>`;
    // arms come from fixed shoulders below the frame; hands follow the rim
    for (const sg of [-1, 1]) {
      const a = (sg * 58 + rot) * R;
      const hx = Math.sin(a) * 232, hy = -Math.cos(a) * 232;
      const sx = sg * 330, sy = 640;
      s += CAP(sx, sy, 150, hx, hy + 40, 96, OUT) + CAP(sx, sy, 142, hx, hy + 40, 88, p.hoodie);
      s += CAP(lerp(sx, hx, 0.85), lerp(sy, hy + 40, 0.85), 92, hx, hy + 40, 90, p.hoodieLo, 3);
      s += hand(p, { x: hx, y: hy + 30, rot: f(sg * 25 + rot * 0.6), scale: 1.35, pose: 'fist', flip: sg > 0 });
    }
    return s;
  }

  G.CHAR = { PAL, figure, head, hand, phone, phoneCharging, wheel, uid, OUT };
})(typeof window !== 'undefined' ? window : globalThis);
