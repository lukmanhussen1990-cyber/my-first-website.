// TikTok-style karaoke captions: 1-4 words at a time, current word in yellow.
import { easeOutBack, clamp } from './util.js';

const clean = (s) => s.replace(/[.,!?;:"]/g, '').toUpperCase();

export function chunkWords(words, maxWords = 3, maxChars = 16) {
  const chunks = [];
  let cur = [];
  const len = (arr) => arr.reduce((a, w) => a + clean(w.text).length, 0) + Math.max(0, arr.length - 1);
  words.forEach((w, i) => {
    if (cur.length && (cur.length >= maxWords || len([...cur, w]) > maxChars)) { chunks.push(cur); cur = []; }
    cur.push({ ...w, i });
    if (/[.,!?]$/.test(w.text)) { chunks.push(cur); cur = []; }
  });
  if (cur.length) chunks.push(cur);
  return chunks.map((c) => ({ words: c, start: c[0].start, end: c[c.length - 1].end }));
}

export class Captions {
  constructor(container, words, W, H, o = {}) {
    this.words = words;
    this.chunks = chunkWords(words);
    const el = (this.el = document.createElement('div'));
    const fs = Math.round(W * 0.074);
    Object.assign(el.style, {
      position: 'absolute', left: '50%', top: `${Math.round(H * 0.645)}px`, width: `${Math.round(W * 0.86)}px`,
      transform: 'translate(-50%, -50%)', textAlign: 'center', fontFamily: 'Montserrat, Arial Black, sans-serif',
      fontWeight: '900', fontSize: `${fs}px`, lineHeight: '1.08', letterSpacing: '0.005em', color: '#ffffff',
      WebkitTextStroke: `${Math.round(fs * 0.17)}px #000`, paintOrder: 'stroke fill',
      textShadow: `0 ${Math.round(fs * 0.06)}px ${Math.round(fs * 0.1)}px rgba(0,0,0,0.55)`, pointerEvents: 'none',
      zIndex: 5,
    });
    container.appendChild(el);
    if (o.handle) {
      const wm = document.createElement('div');
      wm.textContent = o.handle;
      Object.assign(wm.style, { position: 'absolute', left: 0, right: 0, top: `${Math.round(H * 0.82)}px`, textAlign: 'center',
        fontFamily: 'Montserrat, sans-serif', fontWeight: '800', fontSize: `${Math.round(W * 0.022)}px`, color: 'rgba(255,255,255,0.55)', zIndex: 4 });
      container.appendChild(wm);
    }
    this.last = '';
  }

  update(t) {
    let ci = -1;
    for (let i = 0; i < this.chunks.length; i++) if (this.chunks[i].start <= t + 0.02) ci = i;
    if (ci < 0 || t > this.chunks[this.chunks.length - 1].end + 0.6) { this.set(''); return; }
    const ch = this.chunks[ci];
    let active = ch.words[0].i;
    for (const w of ch.words) if (w.start <= t + 0.02) active = w.i;
    const html = ch.words.map((w) => `<span style="color:${w.i === active ? '#FFD21F' : '#FFFFFF'}">${clean(w.text)}</span>`).join(' ');
    this.set(html);
    const k = easeOutBack(clamp((t - ch.start) / 0.1), 2.2);
    this.el.style.transform = `translate(-50%, -50%) scale(${0.86 + 0.14 * k})`;
  }

  set(html) { if (html !== this.last) { this.el.innerHTML = html; this.last = html; } }
}
