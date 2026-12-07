import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";

(function initScrollScene() {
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
  const camera = new THREE.PerspectiveCamera(44, 1, 0.1, 140);
  camera.position.set(0, 2.5, 9.2);

  const isLightTheme = () => document.documentElement.getAttribute("data-theme") === "light";
  const fog = new THREE.FogExp2(isLightTheme() ? 0xfafafa : 0x0a0b0e, 0.048);
  scene.fog = fog;

  // ---------------- Layer 1: Continuous Kinetic Wireframe Topography ----------------
  const segX = 82;
  const segZ = 54;
  const planeGeo = new THREE.PlaneGeometry(34, 22, segX, segZ);
  planeGeo.rotateX(-Math.PI / 2);
  const basePos = planeGeo.attributes.position.array.slice();

  const wireMat = new THREE.MeshBasicMaterial({
    color: 0xfafafa,
    wireframe: true,
    transparent: true,
    opacity: 0.20,
  });
  const terrain = new THREE.Mesh(planeGeo, wireMat);
  terrain.position.set(0.6, -1.85, -1.6);
  terrain.rotation.z = -0.04;
  scene.add(terrain);

  // ---------------- Layer 2: Multi-Depth Parallax Dust / Starfield ----------------
  const dustCount = 460;
  const dustGeo = new THREE.BufferGeometry();
  const dustPos = new Float32Array(dustCount * 3);
  const dustSeeds = [];
  for (let i = 0; i < dustCount; i++) {
    const x = (Math.random() - 0.5) * 28;
    const z = (Math.random() - 0.5) * 18;
    const skyY = (Math.random() - 0.35) * 9.5;
    dustSeeds.push({ x, z, skyY, ph: Math.random() * Math.PI * 2, lift: 0.35 + Math.random() * 0.55 });
    dustPos[i * 3] = x;
    dustPos[i * 3 + 1] = -1.0;
    dustPos[i * 3 + 2] = z - 1.5;
  }
  dustGeo.setAttribute("position", new THREE.BufferAttribute(dustPos, 3));
  const dustMat = new THREE.PointsMaterial({
    color: 0xfafafa,
    size: 0.068,
    transparent: true,
    opacity: 0.65,
  });
  scene.add(new THREE.Points(dustGeo, dustMat));

  // ---------------- Layer 3: Scroll-Revealed Architectural CAD Orbital Rings & Prism ----------------
  const cadGroup = new THREE.Group();
  cadGroup.position.set(3.8, -4.5, -2.5);
  scene.add(cadGroup);

  const outerIco = new THREE.IcosahedronGeometry(1.95, 1);
  const cadWireMat = new THREE.LineBasicMaterial({ color: 0xfafafa, transparent: true, opacity: 0.0 });
  const cadOuter = new THREE.LineSegments(new THREE.EdgesGeometry(outerIco), cadWireMat);
  cadGroup.add(cadOuter);

  const innerOct = new THREE.OctahedronGeometry(0.95, 0);
  const cadInnerMat = new THREE.LineBasicMaterial({ color: 0xfafafa, transparent: true, opacity: 0.0 });
  const cadInner = new THREE.LineSegments(new THREE.EdgesGeometry(innerOct), cadInnerMat);
  cadGroup.add(cadInner);

  // 2 sweeping hairline meridian orbital rings across the mid/lower scroll space
  const ringGroup = new THREE.Group();
  ringGroup.position.set(0, 0, -3.2);
  scene.add(ringGroup);

  const ringMats = [];
  const ringConfigs = [
    { r: 5.4, rx: 1.18, ry: 0.25 },
    { r: 7.2, rx: -1.05, ry: -0.35 },
  ];
  const ringMeshes = ringConfigs.map((cfg) => {
    const pts = [];
    for (let i = 0; i <= 128; i++) {
      const a = (i / 128) * Math.PI * 2;
      pts.push(new THREE.Vector3(Math.cos(a) * cfg.r, Math.sin(a) * cfg.r, 0));
    }
    const g = new THREE.BufferGeometry().setFromPoints(pts);
    const m = new THREE.LineBasicMaterial({ color: 0xfafafa, transparent: true, opacity: 0.0 });
    ringMats.push(m);
    const line = new THREE.Line(g, m);
    line.rotation.set(cfg.rx, cfg.ry, 0);
    ringGroup.add(line);
    return line;
  });

  // Theme sync
  let themeInk = 0xfafafa;
  let themeLight = false;
  function syncTheme() {
    themeLight = isLightTheme();
    themeInk = themeLight ? 0x09090b : 0xfafafa;
    wireMat.color.setHex(themeInk);
    dustMat.color.setHex(themeInk);
    cadWireMat.color.setHex(themeInk);
    cadInnerMat.color.setHex(themeInk);
    ringMats.forEach((m) => m.color.setHex(themeInk));
    fog.color.setHex(themeLight ? 0xfafafa : 0x0a0b0e);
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

  // Pointer & Ripple state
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
    rippleX = nx * 9.0;
    rippleZ = -ny * 5.5;
    ripple = 1.0;
  }, { passive: true });

  // Hovering a project card triggers a subtle pulse across the 3D terrain
  document.querySelectorAll(".project-row").forEach((card, idx) => {
    card.addEventListener("pointerenter", () => {
      rippleX = (idx - 1) * 4.5;
      rippleZ = 0.0;
      ripple = 0.72;
    }, { passive: true });
  });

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
  function smoothstep(edge0, edge1, x) {
    const t = clamp01((x - edge0) / (edge1 - edge0));
    return t * t * (3 - 2 * t);
  }
  function lerp(a, b, t) { return a + (b - a) * t; }

  const clock = new THREE.Clock();

  function frame() {
    requestAnimationFrame(frame);
    if (document.hidden) return;

    const t = clock.getElapsedTime();
    pointer.x += (pointer.tx - pointer.x) * 0.06;
    pointer.y += (pointer.ty - pointer.y) * 0.06;
    smoothScroll += (targetScroll - smoothScroll) * 0.085;
    ripple *= 0.945;

    const s = smoothScroll; // 0.0 (top) -> 1.0 (bottom)

    // Update Scroll HUD rail
    if (hudThumb) hudThumb.style.top = `${(s * 100).toFixed(1)}%`;
    if (hudLabel) {
      const actIdx = s < 0.22 ? 0 : (s < 0.56 ? 1 : (s < 0.82 ? 2 : 3));
      hudLabel.textContent = ACT_LABELS[actIdx];
    }

    // --- Act Blending Weights ---
    // wTop: Hero topography prominence (high at top, settles calmly in middle, rises softly at bottom)
    const wCalmMid = smoothstep(0.22, 0.55, s);
    const wBottom = smoothstep(0.62, 0.96, s);
    const wCad = smoothstep(0.16, 0.42, s);
    const wRings = smoothstep(0.32, 0.65, s);

    // Terrain opacity: rich in Hero (0.20), calm architectural blueprint in Work/Notes (0.095), horizon glow in Stack (0.12)
    const baseWireOp = themeLight ? 0.20 : 0.21;
    wireMat.opacity = lerp(baseWireOp, baseWireOp * 0.44, wCalmMid) + wBottom * 0.03;

    // Terrain position & wave calm-down on scroll
    const waveAmp = lerp(1.0, 0.58, wCalmMid);
    terrain.position.y = lerp(-1.85, -3.2, wCalmMid) + wBottom * 0.85;
    terrain.rotation.z = -0.04 + s * 0.14;
    terrain.rotation.y = s * 0.28;

    const pos = planeGeo.attributes.position;
    const arr = pos.array;
    const mx = pointer.x * 9.0;
    const mz = -pointer.y * 5.5;

    for (let i = 0; i < pos.count; i++) {
      const ix = i * 3;
      const bx = basePos[ix];
      const bz = basePos[ix + 2];

      let y = (Math.sin(bx * 0.42 + t * 0.8 + s * 3.5) * 0.36 + Math.cos(bz * 0.50 - t * 0.62 - s * 2.2) * 0.34) * waveAmp;
      y += Math.sin((bx + bz) * 0.28 + t * 0.42) * 0.22 * waveAmp;

      // Cursor gravity elevation
      const dx = bx - mx;
      const dz = bz - mz;
      const d2 = dx * dx + dz * dz;
      y += Math.exp(-d2 * 0.10) * (1.15 * lerp(1.0, 0.72, wCalmMid));

      // Click / project-hover ripple
      if (ripple > 0.012) {
        const rdx = bx - rippleX;
        const rdz = bz - rippleZ;
        const dist = Math.sqrt(rdx * rdx + rdz * rdz);
        y += Math.sin(dist * 2.1 - (1 - ripple) * 15.0) * ripple * 0.48 * Math.exp(-dist * 0.16);
      }

      arr[ix + 1] = y;
    }
    pos.needsUpdate = true;

    // --- Layer 2: Dust lifts smoothly from terrain summits into 3D parallax starfield on scroll ---
    const dp = dustGeo.attributes.position.array;
    const starMix = smoothstep(0.18, 0.62, s);
    for (let i = 0; i < dustCount; i++) {
      const sd = dustSeeds[i];
      const wave = (Math.sin(sd.x * 0.42 + t * 0.8 + s * 3.5) * 0.36 + Math.cos(sd.z * 0.50 - t * 0.62 - s * 2.2) * 0.34) * waveAmp;
      const terrainY = terrain.position.y + wave + sd.lift + Math.sin(t * 1.2 + sd.ph) * 0.20;
      const starY = sd.skyY + Math.sin(t * 0.5 + sd.ph) * 0.28 - (s - 0.5) * 3.2;
      dp[i * 3] = sd.x + Math.cos(t * 0.2 + sd.ph) * 0.12 * starMix;
      dp[i * 3 + 1] = lerp(terrainY, starY, starMix);
    }
    dustGeo.attributes.position.needsUpdate = true;
    dustMat.opacity = (themeLight ? 0.52 : 0.66) * lerp(1.0, 0.78, starMix);

    // --- Layer 3: Architectural CAD Prism rises & drifts gracefully across Acts II–IV ---
    cadGroup.visible = wCad > 0.01;
    if (cadGroup.visible) {
      // Moves smoothly from right periphery in Portfolio -> left-center horizon in Stack
      cadGroup.position.x = lerp(5.4, -4.2, smoothstep(0.25, 0.88, s)) + pointer.x * 0.45;
      cadGroup.position.y = lerp(-3.8, 0.25, smoothstep(0.18, 0.52, s)) + Math.sin(t * 0.9) * 0.18 - pointer.y * 0.25;
      cadGroup.position.z = lerp(-3.6, -1.8, wBottom);
      const cadScale = lerp(0.75, 1.12, wBottom);
      cadGroup.scale.setScalar(cadScale);

      cadOuter.rotation.y = t * 0.14 + s * 4.2 + pointer.x * 0.35;
      cadOuter.rotation.x = t * 0.08 + s * 2.1 - pointer.y * 0.25;
      cadInner.rotation.y = -t * 0.26 - s * 3.2;
      cadInner.rotation.x = t * 0.18 + s * 1.6;

      cadWireMat.opacity = wCad * (themeLight ? 0.22 : 0.20) * lerp(0.85, 1.15, wBottom);
      cadInnerMat.opacity = wCad * (themeLight ? 0.34 : 0.32);
    }

    // --- Layer 4: Sweeping Hairline Orbital Meridian Rings in Acts III–IV ---
    ringGroup.visible = wRings > 0.01;
    if (ringGroup.visible) {
      ringGroup.rotation.y = s * 1.8 + pointer.x * 0.22;
      ringGroup.rotation.x = (s - 0.5) * 0.7 - pointer.y * 0.15;
      ringMeshes[0].rotation.z = t * 0.05 + s * 1.2;
      ringMeshes[1].rotation.z = -t * 0.04 - s * 0.9;
      const rOp = wRings * (themeLight ? 0.15 : 0.14);
      ringMats[0].opacity = rOp;
      ringMats[1].opacity = rOp * 0.75;
    }

    // --- Cinematic Continuous Scroll Camera Choreography ---
    // Hero: low dramatic angle -> Portfolio: elevated isometric sweep -> Notes: calm wide drift -> Stack: centered horizon
    const camX = pointer.x * 0.65 + Math.sin(s * Math.PI * 1.5) * 1.35;
    const camY = lerp(2.55, 4.4, smoothstep(0.05, 0.45, s)) - smoothstep(0.55, 1.0, s) * 2.4 + pointer.y * 0.28;
    const camZ = lerp(9.4, 7.6, smoothstep(0.0, 0.5, s)) + smoothstep(0.5, 1.0, s) * 1.5;
    camera.position.set(camX, camY, camZ);
    camera.lookAt(
      lerp(0.3, -0.35, wBottom),
      lerp(-0.55, -0.15, wCalmMid),
      0
    );

    renderer.render(scene, camera);
  }

  frame();
})();
