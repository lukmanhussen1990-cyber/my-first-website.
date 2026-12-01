// Renderer, lighting, sky, post-processing and camera helpers.
import * as THREE from 'three';
import { EffectComposer } from 'three/examples/jsm/postprocessing/EffectComposer.js';
import { RenderPass } from 'three/examples/jsm/postprocessing/RenderPass.js';
import { GTAOPass } from 'three/examples/jsm/postprocessing/GTAOPass.js';
import { BokehPass } from 'three/examples/jsm/postprocessing/BokehPass.js';
import { OutputPass } from 'three/examples/jsm/postprocessing/OutputPass.js';
import { ShaderPass } from 'three/examples/jsm/postprocessing/ShaderPass.js';
import { FXAAShader } from 'three/examples/jsm/shaders/FXAAShader.js';
import { RoomEnvironment } from 'three/examples/jsm/environments/RoomEnvironment.js';
import { UnrealBloomPass } from 'three/examples/jsm/postprocessing/UnrealBloomPass.js';

// Camera-motion blur: samples along the screen-space motion of the focus plane (whip pans, punch-ins).
const MotionBlurShader = {
  uniforms: { tDiffuse: { value: null }, uDir: { value: new THREE.Vector2() } },
  vertexShader: `varying vec2 vUv; void main(){ vUv = uv; gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`,
  fragmentShader: `uniform sampler2D tDiffuse; uniform vec2 uDir; varying vec2 vUv;
    void main(){ vec4 c = vec4(0.0); float w = 0.0;
      for (int i = 0; i < 16; i++) { float k = float(i) / 15.0 - 0.5; float wi = 1.0 - abs(k); c += texture2D(tDiffuse, vUv + uDir * k) * wi; w += wi; }
      gl_FragColor = c / w; }`,
};
import { wobble } from './util.js';

const SKY_VS = `varying vec3 vDir; void main(){ vDir = normalize(position); gl_Position = projectionMatrix * modelViewMatrix * vec4(position,1.0); }`;
const SKY_FS = `uniform vec3 top; uniform vec3 horizon; uniform vec3 bottom; varying vec3 vDir;
void main(){ float h = vDir.y; vec3 c = h > 0.0 ? mix(horizon, top, pow(clamp(h,0.0,1.0), 0.55)) : mix(horizon, bottom, pow(clamp(-h*3.0,0.0,1.0),0.6));
gl_FragColor = vec4(c, 1.0); }`;

export const DEFAULT_ENV = {
  skyTop: 0x5f9fe0, skyHorizon: 0xcfe6fb, skyBottom: 0xb9c6cf,
  fog: 0xcfe2f5, fogNear: 40, fogFar: 220,
  sun: 0xfff1de, sunIntensity: 2.7, sunDir: [0.45, 1.0, 0.35],
  hemiSky: 0xdcefff, hemiGround: 0x9b9282, hemi: 0.9, envIntensity: 0.55, exposure: 1.0,
  bloom: null, // { strength, radius, threshold }
};

export class Stage {
  constructor(container, W, H, quality = 'final', flags = {}) {
    this.W = W; this.H = H; this.quality = quality;
    const draft = quality === 'draft';
    const r = (this.renderer = new THREE.WebGLRenderer({ antialias: false, preserveDrawingBuffer: true }));
    r.setPixelRatio(1); r.setSize(W, H);
    r.shadowMap.enabled = true; r.shadowMap.type = THREE.PCFSoftShadowMap;
    r.toneMapping = THREE.NeutralToneMapping;
    r.outputColorSpace = THREE.SRGBColorSpace;
    container.appendChild(r.domElement);

    const scene = (this.scene = new THREE.Scene());
    const pm = new THREE.PMREMGenerator(r);
    scene.environment = pm.fromScene(new RoomEnvironment(), 0.04).texture;
    this.camera = new THREE.PerspectiveCamera(40, W / H, 0.05, 1200);

    this.hemi = new THREE.HemisphereLight(0xffffff, 0x888888, 1); scene.add(this.hemi);
    const sun = (this.sun = new THREE.DirectionalLight(0xffffff, 2.5));
    sun.castShadow = flags.shadow !== false;
    sun.shadow.mapSize.set(draft ? 1024 : 2048, draft ? 1024 : 2048);
    sun.shadow.bias = -0.0005; sun.shadow.normalBias = 0.025;
    scene.add(sun, sun.target);
    this.shadowAt(new THREE.Vector3(), 12);

    this.sky = new THREE.Mesh(new THREE.SphereGeometry(1000, 32, 16), new THREE.ShaderMaterial({
      uniforms: { top: { value: new THREE.Color() }, horizon: { value: new THREE.Color() }, bottom: { value: new THREE.Color() } },
      vertexShader: SKY_VS, fragmentShader: SKY_FS, side: THREE.BackSide, depthWrite: false, fog: false,
    }));
    this.sky.renderOrder = -10; this.sky.frustumCulled = false;
    scene.add(this.sky);
    scene.fog = new THREE.Fog(0xffffff, 50, 300);

    const comp = (this.composer = new EffectComposer(r));
    comp.setPixelRatio(1); comp.setSize(W, H);
    comp.addPass(new RenderPass(scene, this.camera));
    if (!draft && flags.ao !== false) {
      const ao = (this.ao = new GTAOPass(scene, this.camera, W, H));
      const orig = GTAOPass.prototype.setSize;
      ao.setSize = function (w, h) { orig.call(this, Math.round(w * 0.5), Math.round(h * 0.5)); };
      ao.setSize(W, H);
      ao.updateGtaoMaterial({ radius: 0.45, distanceExponent: 1.4, thickness: 1.2, scale: 1.15, samples: 12 });
      ao.updatePdMaterial({ lumaPhi: 10, depthPhi: 2, normalPhi: 3, radius: 5, rings: 2, samples: 10 });
      ao.blendIntensity = 1.0;
      comp.addPass(ao);
    }
    this.bloom = new UnrealBloomPass(new THREE.Vector2(Math.round(W / 2), Math.round(H / 2)), 0.8, 0.5, 0.85);
    this.bloom.enabled = false;
    comp.addPass(this.bloom);
    if (!draft && flags.dof !== false) {
      this.bokeh = new BokehPass(scene, this.camera, { focus: 5, aperture: 0.002, maxblur: 0.01 });
      this.bokeh.enabled = false;
      comp.addPass(this.bokeh);
    }
    this.mblur = new ShaderPass(MotionBlurShader); this.mblur.enabled = false; comp.addPass(this.mblur);
    comp.addPass(new OutputPass());
    const fxaa = new ShaderPass(FXAAShader);
    fxaa.material.uniforms.resolution.value.set(1 / W, 1 / H);
    comp.addPass(fxaa);

    this.sets = [];
    this.applyEnv(DEFAULT_ENV);
  }

  addSet(set) { this.sets.push(set); set.group.visible = false; if (set.group.parent !== this.scene) this.scene.add(set.group); return set; }

  useSet(set) {
    if (this.current === set) return;
    for (const s of this.sets) s.group.visible = s.group === set.group;
    this.current = set;
    this.applyEnv({ ...DEFAULT_ENV, ...(set.env || {}) });
  }

  applyEnv(env) {
    this.env = env;
    const u = this.sky.material.uniforms;
    u.top.value.set(env.skyTop); u.horizon.value.set(env.skyHorizon); u.bottom.value.set(env.skyBottom);
    this.scene.fog.color.set(env.fog); this.scene.fog.near = env.fogNear; this.scene.fog.far = env.fogFar;
    this.sun.color.set(env.sun); this.sun.intensity = env.sunIntensity;
    this.hemi.color.set(env.hemiSky); this.hemi.groundColor.set(env.hemiGround); this.hemi.intensity = env.hemi;
    this.scene.environmentIntensity = env.envIntensity;
    this.renderer.toneMappingExposure = env.exposure;
    this.sunDir = new THREE.Vector3(...env.sunDir).normalize();
    if (this.bloom) {
      this.bloom.enabled = !!env.bloom;
      if (env.bloom) { this.bloom.strength = env.bloom.strength; this.bloom.radius = env.bloom.radius; this.bloom.threshold = env.bloom.threshold; }
    }
  }

  // Keep the shadow map tight around the action for crisp shadows.
  shadowAt(center, size = 12) {
    const s = this.sun;
    const d = this.sunDir || new THREE.Vector3(0.45, 1, 0.35).normalize();
    s.target.position.copy(center);
    s.position.copy(center).addScaledVector(d, 60);
    const c = s.shadow.camera;
    c.left = -size; c.right = size; c.top = size; c.bottom = -size; c.near = 1; c.far = 160;
    c.updateProjectionMatrix();
  }

  // Place camera; shake adds a subtle handheld feel.
  cam(pos, target, o = {}) {
    const c = this.camera;
    const p = pos.clone(), tg = target.clone();
    if (o.shake) {
      const t = o.t ?? 0, a = o.shake;
      p.x += wobble(t * 1.3, 1) * a; p.y += wobble(t * 1.1, 2) * a * 0.7;
      tg.x += wobble(t * 0.9, 3) * a * 0.6; tg.y += wobble(t * 1.2, 4) * a * 0.6;
    }
    c.position.copy(p); c.up.set(0, 1, 0); c.lookAt(tg);
    if (o.roll) c.rotateZ(o.roll);
    c.fov = o.fov ?? 40; c.updateProjectionMatrix();
    this.sky.position.copy(p);
    this.dof(o.dof === false ? null : (o.dof ?? null), p.distanceTo(o.focusAt ?? tg));
  }

  dof(amount, focus) {
    if (!this.bokeh) return;
    if (!amount) { this.bokeh.enabled = false; return; }
    this.bokeh.enabled = true;
    const u = this.bokeh.uniforms;
    u.focus.value = focus; u.aperture.value = 0.0028 * amount; u.maxblur.value = 0.0078 * amount;
  }

  // Screen-space blur vector (UV units). Tiny vectors are skipped.
  motionBlur(dir) {
    if (!dir || dir.length() < 0.004) { this.mblur.enabled = false; return; }
    const v = dir.clone(); if (v.length() > 0.12) v.setLength(0.12);
    this.mblur.enabled = true; this.mblur.uniforms.uDir.value.copy(v);
  }

  render() { this.composer.render(); }
}
