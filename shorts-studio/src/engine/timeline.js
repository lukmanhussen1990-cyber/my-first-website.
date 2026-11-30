// Shots are anchored to phrases in the narration, so cuts land exactly on the words.
const norm = (s) => s.toLowerCase().replace(/[^a-z0-9' -]/g, '').replace(/-/g, ' ').split(/\s+/).filter(Boolean);

export function makeFinder(words) {
  const flat = [];
  words.forEach((w, i) => norm(w.text).forEach((t) => flat.push({ t, i })));
  return function find(phrase, from = 0) {
    const p = norm(phrase);
    for (let k = 0; k <= flat.length - p.length; k++) {
      if (flat[k].i < from) continue;
      if (p.every((x, j) => flat[k + j].t === x)) return flat[k].i;
    }
    throw new Error(`phrase not found in narration: "${phrase}" (from word ${from})`);
  };
}

export function resolveShots(shots, words, lead = 0.05) {
  const find = makeFinder(words);
  let from = 0;
  return shots.map((s, idx) => {
    let start, wi = from;
    if (typeof s.at === 'number') start = s.at;
    else { wi = find(s.at, from); from = wi; start = idx === 0 ? 0 : words[wi].start - lead; }
    const timeOf = (phrase, which = 'start') => { const i = find(phrase, wi); return words[i][which]; };
    return { ...s, start: Math.max(0, start + (s.offset || 0)), wi, timeOf };
  });
}
