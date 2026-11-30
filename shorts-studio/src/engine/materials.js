// Cached flat-shaded materials: the low-poly "faceted" look comes from flatShading.
import * as THREE from 'three';

const cache = new Map();
export function mat(color, o = {}) {
  const key = `${color}|${o.rough}|${o.metal}|${o.flat}|${o.emissive}|${o.ei}|${o.opacity}|${o.side}|${o.map?.uuid}|${o.alphaTest}|${o.fog}`;
  if (cache.has(key)) return cache.get(key);
  const m = new THREE.MeshStandardMaterial({
    color, roughness: o.rough ?? 0.82, metalness: o.metal ?? 0, flatShading: o.flat ?? true,
    map: o.map ?? null, alphaTest: o.alphaTest ?? 0, side: o.side ?? THREE.FrontSide,
    transparent: (o.opacity ?? 1) < 1, opacity: o.opacity ?? 1, fog: o.fog ?? true,
  });
  if (o.emissive != null) { m.emissive = new THREE.Color(o.emissive); m.emissiveIntensity = o.ei ?? 1; }
  if (o.opacity != null && o.opacity < 1) m.depthWrite = false;
  cache.set(key, m);
  return m;
}

// Unlit material for glowing things (signs, lights, screens).
export function glow(color, o = {}) {
  return new THREE.MeshBasicMaterial({ color, map: o.map ?? null, toneMapped: o.toneMapped ?? false, fog: o.fog ?? true,
    transparent: o.opacity != null, opacity: o.opacity ?? 1, side: o.side ?? THREE.FrontSide });
}

export const PAL = {
  skin: 0xf0c4a0, skinOld: 0xe9bf9f,
  white: 0xf5f5f2, black: 0x161616, dark: 0x2a2a2a,
  red: 0xd8433a, darkRed: 0x9e2b26, purple: 0x6a3fa6, green: 0x2f8f57, blue: 0x2f6fd0,
  jeans: 0x3a5f9e, khaki: 0xc9b48a, grey: 0x9a9a9a, yellow: 0xf6c431, orange: 0xef8a2c,
};
