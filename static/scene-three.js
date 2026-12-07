import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";

(function initCalmTopography() {
  const canvas = document.getElementById("scene-webgl");
  if (!canvas) return;

  const reducedMotion = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  if (reducedMotion) return;

  let renderer;
  try {
    renderer = new THREE.WebGLRenderer({
      canvas,
      antialias: true,
      alpha: true,
      powerPreference: "high-performance",
    });
  } catch {
    return;
  }

  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(40, 1, 0.1, 140);
  camera.position.set(0, 2.8, 10.2);

  const isLightTheme = () => document.documentElement.getAttribute("data-theme") === "light";
  const fog = new THREE.FogExp2(isLightTheme() ? 0xfafafa : 0x0d0f14, 0.062);
  scene.fog = fog;

  // ---------------- Layer 1: Calm Parallel Topographic Contour Ribbons (Zero Diagonal Moiré) ----------------
  const ribbonGroup = new THREE.Group();
  ribbonGroup.position.set(0, -1.6, -1.2);
  scene.add(ribbonGroup);

  const NUM_RIBBONS = 24;
  const POINTS_PER_RIBBON = 96;
  const SPAN_X = 32;
  const SPAN_Z = 18;

  const ribbons = [];
  for (let r = 0; r < NUM_RIBBONS; r++) {
    const zNorm = r / (NUM_RIBBONS - 1); // 0 (back) -> 1 (front)
    const z = (zNorm - 0.5) * SPAN_Z;
    const positions = new Float32Array(POINTS_PER_RIBBON * 3);
    for (let i = 0; i < POINTS_PER_RIBBON; i++) {
      const x = ((i / (POINTS_PER_RIBBON - 1)) - 0.5) * SPAN_X;
      positions[i * 3] = x;
      positions[i * 3 + 1] = 0;
      positions[i * 3 + 2] = z;
    }
    const geo = new THREE.BufferGeometry();
    geo.setAttribute("position", new THREE.BufferAttribute(positions, 3));
    // Gentle depth falloff: mid-ribbons clearest, far back and very front fade softly
    const depthBell = Math.sin(zNorm * Math.PI);
    const mat = new THREE.LineBasicMaterial({
      color: 0xd4d8e2,
      transparent: true,
      opacity: 0.05 + depthBell * 0.11,
    });
    const line = new THREE.Line(geo, mat);
    ribbonGroup.add(line);
    ribbons.push({ geo, mat, z, depthBell });
  }

  // ---------------- Layer 2: Soft Circular Bokeh Dust (No Harsh Square Pixels) ----------------
  function makeSoftDotTexture() {
    const c = document.createElement("canvas");
    c.width = 64;
    c.height = 64;
    const ctx = c.getContext("2d");
    const g = ctx.createRadialGradient(32, 32, 0, 32, 32, 32);
    g.addColorStop(0, "rgba(255,255,255,0.95)");
    g.addColorStop(0.35, "rgba(255,255,255,0.35)");
    g.addColorStop(1, "rgba(255,255,255,0)");
    ctx.fillStyle = g;
    ctx.fillRect(0, 0, 64, 64);
    const tex = new THREE.CanvasTexture(c);
    return tex;
  }

  const dustCount = 110;
  const dustGeo = new THREE.BufferGeometry();
  const dustPos = new Float32Array(dustCount * 3);
  const dustSeeds = [];
  for (let i = 0; i < dustCount; i++) {
    const x = (Math.random() - 0.5) * 26;
    const z = (Math.random() - 0.5) * 16;
    const skyY = (Math.random() - 0.3) * 8.0;
    dustSeeds.push({ x, z, skyY, ph: Math.random() * Math.PI * 2, lift: 0.45 + Math.random() * 0.8 });
    dustPos[i * 3] = x;
    dustPos[i * 3 + 1] = skyY;
    dustPos[i * 3 + 2] = z - 1.4;
  }
  dustGeo.setAttribute("position", new THREE.BufferAttribute(dustPos, 3));
  const dustMat = new THREE.PointsMaterial({
    color: 0xe4e8f0,
    map: makeSoftDotTexture(),
    size: 0.22,
    transparent: true,
    opacity: 0.38,
    depthWrite: false,
  });
  scene.add(new THREE.Points(dustGeo, dustMat));

  // ---------------- Layer 3: Subtle Sweeping Horizon Arcs for Lower Scroll Acts ----------------
  const arcGroup = new THREE.Group();
  arcGroup.position.set(0, -0.3, -4.5);
  scene.add(arcGroup);

  const arcDefs = [
    { r: 5.8, rx: 1.24, ry: 0.16, baseOp: 0.085 },
    { r: 8.2, rx: 1.16, ry: -0.22, baseOp: 0.055 },
  ];
  const arcs = arcDefs.map((def) => {
    const pts = [];
    for (let i = 0; i <= 140; i++) {
      const a = (i / 140) * Math.PI * 2;
      pts.push(new THREE.Vector3(Math.cos(a) * def.r, Math.sin(a) * def.r, 0));
    }
    const g = new THREE.BufferGeometry().setFromPoints(pts);
    const m = new THREE.LineBasicMaterial({ color: 0xd4d8e2, transparent: true, opacity: 0 });
    const line = new THREE.Line(g, m);
    line.rotation.set(def.rx, def.ry, 0);
    arcGroup.add(line);
    return { line, mat: m, baseOp: def.baseOp };
  });

  // Theme sync
  let themeLight = false;
  function syncTheme() {
    themeLight = isLightTheme();
    const ink = themeLight ? 0x18181b : 0xd4d8e2;
    ribbons.forEach((rb) => rb.mat.color.setHex(ink));
    dustMat.color.setHex(ink);
    arcs.forEach((a) => a.mat.color.setHex(ink));
    fog.color.setHex(themeLight ? 0xfafafa : 0x0d0f14);
  }
  syncTheme();
  new MutationObserver(syncTheme).observe(document.documentElement, {
    attributes: true,
    attributeFilter: ["data-theme"],
  });

  function resize() {
    const w = window.innerWidth;
    const h = window.innerHeight;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  resize();
  window.addEventListener("resize", resize, { passive: true });

  // Gentle damped pointer & click ripple
  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  let ripple = 0;
  let rippleX = 0;
  let rippleZ = 0;

  window.addEventListener("pointermove", (e) => {
    pointer.tx = (e.clientX / window.innerWidth) * 2 - 1;
    pointer.ty = -((e.clientY / window.innerHeight) * 2 - 1);
  }, { passive: true });

  window.addEventListener("pointerdown", (e) => {
    const nx = (e.clientX / window.innerWidth) * 2 - 1;
    const ny = -((e.clientY / window.innerHeight) * 2 - 1);
    rippleX = nx * 8.0;
    rippleZ = -ny * 4.5;
    ripple = 0.75;
  }, { passive: true });

  // Scroll tracking + Scroll HUD
  let targetScroll = 0;
  let smoothScroll = 0;
  const hudThumb = document.getElementById("scroll-hud-thumb");
  const hudLabel = document.getElementById("scroll-hud-label");
  const ACT_LABELS = ["00 · TOPO", "01 · WORK", "02 · NOTES", "03 · STACK"];

  function readScroll() {
    const maxScroll = Math.max(1, document.documentElement.scrollHeight - window.innerHeight);
    targetScroll = Math.min(1, Math.max(0, window.scrollY / maxScroll));
  }
  readScroll();
  window.addEventListener("scroll", readScroll, { passive: true });
  window.addEventListener("resize", readScroll, { passive: true });

  function clamp01(v) { return Math.min(1, Math.max(0, v)); }
  function smoothstep(e0, e1, x) {
    const t = clamp01((x - e0) / (e1 - e0));
    return t * t * (3 - 2 * t);
  }
  function lerp(a, b, t) { return a + (b - a) * t; }

  const clock = new THREE.Clock();

  function frame() {
    requestAnimationFrame(frame);
    if (document.hidden) return;

    const t = clock.getElapsedTime();
    pointer.x += (pointer.tx - pointer.x) * 0.04;
    pointer.y += (pointer.ty - pointer.y) * 0.04;
    smoothScroll += (targetScroll - smoothScroll) * 0.07;
    ripple *= 0.96;

    const s = smoothScroll;

    if (hudThumb) hudThumb.style.top = `${(s * 100).toFixed(1)}%`;
    if (hudLabel) {
      const actIdx = s < 0.22 ? 0 : (s < 0.56 ? 1 : (s < 0.82 ? 2 : 3));
      hudLabel.textContent = ACT_LABELS[actIdx];
    }

    const wCalm = smoothstep(0.16, 0.52, s);
    const wArcs = smoothstep(0.28, 0.72, s);

    // Slow, meditative wave phase
    const mx = pointer.x * 8.0;
    const mz = -pointer.y * 4.5;
    const amp = lerp(1.0, 0.55, wCalm);
    const opScale = lerp(1.0, 0.45, wCalm) * (themeLight ? 1.15 : 1.0);

    ribbonGroup.position.y = lerp(-1.55, -2.55, wCalm);
    ribbonGroup.rotation.y = s * 0.16;

    for (let r = 0; r < NUM_RIBBONS; r++) {
      const rb = ribbons[r];
      const arr = rb.geo.attributes.position.array;
      const bz = rb.z;
      rb.mat.opacity = (0.055 + rb.depthBell * 0.145) * opScale;

      for (let i = 0; i < POINTS_PER_RIBBON; i++) {
        const ix = i * 3;
        const bx = arr[ix];
        let y = (Math.sin(bx * 0.34 + t * 0.30 + s * 1.8) * 0.38 + Math.cos(bz * 0.42 - t * 0.22) * 0.32) * amp;
        y += Math.sin((bx * 0.22 - bz * 0.28) + t * 0.18) * 0.20 * amp;

        // Soft wide cursor swell (gentle, zero jitter)
        const dx = bx - mx;
        const dz = bz - mz;
        const d2 = dx * dx + dz * dz;
        y += Math.exp(-d2 * 0.08) * 0.52 * amp;

        if (ripple > 0.015) {
          const rdx = bx - rippleX;
          const rdz = bz - rippleZ;
          const dist = Math.sqrt(rdx * rdx + rdz * rdz);
          y += Math.sin(dist * 1.4 - (1 - ripple) * 9.0) * ripple * 0.28 * Math.exp(-dist * 0.16);
        }

        arr[ix + 1] = y;
      }
      rb.geo.attributes.position.needsUpdate = true;
    }

    // Soft floating bokeh dust rises gently as you scroll
    const dp = dustGeo.attributes.position.array;
    const starMix = smoothstep(0.18, 0.65, s);
    for (let i = 0; i < dustCount; i++) {
      const sd = dustSeeds[i];
      const wave = (Math.sin(sd.x * 0.34 + t * 0.30 + s * 1.8) * 0.38 + Math.cos(sd.z * 0.42 - t * 0.22) * 0.32) * amp;
      const terrainY = ribbonGroup.position.y + wave + sd.lift + Math.sin(t * 0.55 + sd.ph) * 0.16;
      const skyY = sd.skyY + Math.sin(t * 0.28 + sd.ph) * 0.22 - (s - 0.5) * 2.2;
      dp[i * 3 + 1] = lerp(terrainY, skyY, starMix);
    }
    dustGeo.attributes.position.needsUpdate = true;
    dustMat.opacity = (themeLight ? 0.26 : 0.36) * lerp(1.0, 0.72, starMix);

    // Whisper-subtle orbital horizon arcs in lower acts
    arcGroup.visible = wArcs > 0.01;
    if (arcGroup.visible) {
      arcGroup.rotation.y = s * 0.8 + pointer.x * 0.12;
      arcGroup.rotation.x = (s - 0.5) * 0.35 - pointer.y * 0.08;
      arcs[0].line.rotation.z = t * 0.025 + s * 0.6;
      arcs[1].line.rotation.z = -t * 0.02 - s * 0.45;
      arcs.forEach((a) => {
        a.mat.opacity = a.baseOp * wArcs * (themeLight ? 1.25 : 1.0);
      });
    }

    // Slow, buttery scroll camera glide
    camera.position.x = pointer.x * 0.42 + Math.sin(s * Math.PI) * 0.7;
    camera.position.y = lerp(2.8, 4.1, smoothstep(0.05, 0.55, s)) - smoothstep(0.55, 1.0, s) * 1.4 + pointer.y * 0.18;
    camera.position.z = lerp(10.2, 8.8, smoothstep(0.0, 0.6, s)) + smoothstep(0.6, 1.0, s) * 1.0;
    camera.lookAt(0, lerp(-0.5, -0.2, wCalm), 0);

    renderer.render(scene, camera);
  }

  frame();
})();
