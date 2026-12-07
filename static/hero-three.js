import * as THREE from "https://cdn.jsdelivr.net/npm/three@0.170.0/build/three.module.js";

(function initHeroTopography() {
  const hero = document.querySelector(".hero");
  const canvas = document.getElementById("hero-webgl");
  if (!hero || !canvas) return;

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
  const camera = new THREE.PerspectiveCamera(42, 1, 0.1, 120);
  camera.position.set(0, 2.5, 9.2);

  // Subtle distance fog matching page theme so far horizon dissolves cleanly
  const isLightTheme = () => document.documentElement.getAttribute("data-theme") === "light";
  const fog = new THREE.FogExp2(isLightTheme() ? 0xfafafa : 0x0a0b0e, 0.058);
  scene.fog = fog;

  // Wide architectural wireframe terrain mesh
  const segX = 84;
  const segZ = 52;
  const planeGeo = new THREE.PlaneGeometry(28, 16, segX, segZ);
  planeGeo.rotateX(-Math.PI / 2);
  const basePos = planeGeo.attributes.position.array.slice();

  const wireMat = new THREE.MeshBasicMaterial({
    color: 0xfafafa,
    wireframe: true,
    transparent: true,
    opacity: 0.21,
  });
  const terrain = new THREE.Mesh(planeGeo, wireMat);
  terrain.position.set(0.8, -1.75, -1.6);
  terrain.rotation.z = -0.045;
  scene.add(terrain);

  // Floating summit dust particles tethered to wave elevation
  const dustCount = 320;
  const dustGeo = new THREE.BufferGeometry();
  const dustPos = new Float32Array(dustCount * 3);
  const dustSeeds = [];
  for (let i = 0; i < dustCount; i++) {
    const x = (Math.random() - 0.5) * 24;
    const z = (Math.random() - 0.5) * 14;
    dustSeeds.push({ x, z, ph: Math.random() * Math.PI * 2, lift: 0.35 + Math.random() * 0.45 });
    dustPos[i * 3] = x + 0.8;
    dustPos[i * 3 + 1] = -1.1;
    dustPos[i * 3 + 2] = z - 1.6;
  }
  dustGeo.setAttribute("position", new THREE.BufferAttribute(dustPos, 3));
  const dustMat = new THREE.PointsMaterial({
    color: 0xfafafa,
    size: 0.072,
    transparent: true,
    opacity: 0.68,
  });
  scene.add(new THREE.Points(dustGeo, dustMat));

  function syncTheme() {
    const light = isLightTheme();
    const ink = light ? 0x09090b : 0xfafafa;
    wireMat.color.setHex(ink);
    wireMat.opacity = light ? 0.22 : 0.21;
    dustMat.color.setHex(ink);
    dustMat.opacity = light ? 0.58 : 0.68;
    fog.color.setHex(light ? 0xfafafa : 0x0a0b0e);
  }
  syncTheme();

  // Watch data-theme changes from Dark/Light toggle
  const mo = new MutationObserver(syncTheme);
  mo.observe(document.documentElement, { attributes: true, attributeFilter: ["data-theme"] });

  function resize() {
    const w = hero.clientWidth || window.innerWidth;
    const h = hero.clientHeight || 480;
    renderer.setSize(w, h, false);
    camera.aspect = w / h;
    camera.updateProjectionMatrix();
  }
  resize();
  window.addEventListener("resize", resize, { passive: true });

  const pointer = { x: 0, y: 0, tx: 0, ty: 0 };
  let ripple = 0;
  let rippleX = 0;
  let rippleZ = 0;
  let scrollProgress = 0;
  let inView = true;

  hero.addEventListener("pointermove", (e) => {
    const rect = hero.getBoundingClientRect();
    pointer.tx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    pointer.ty = -(((e.clientY - rect.top) / rect.height) * 2 - 1);
  }, { passive: true });

  hero.addEventListener("pointerleave", () => {
    pointer.tx = 0;
    pointer.ty = 0;
  }, { passive: true });

  hero.addEventListener("pointerdown", (e) => {
    // Don't hijack link/button clicks, just add tactile ripple
    const rect = hero.getBoundingClientRect();
    const nx = ((e.clientX - rect.left) / rect.width) * 2 - 1;
    const ny = -(((e.clientY - rect.top) / rect.height) * 2 - 1);
    rippleX = nx * 8.5;
    rippleZ = -ny * 5.0;
    ripple = 1.0;
  }, { passive: true });

  window.addEventListener("scroll", () => {
    const h = hero.offsetHeight || 500;
    scrollProgress = Math.min(1.4, Math.max(0, window.scrollY / h));
  }, { passive: true });

  // Pause rendering when Hero is scrolled offscreen to save GPU/battery
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      inView = entries[0]?.isIntersecting ?? true;
    }, { rootMargin: "120px" });
    io.observe(hero);
  }

  const clock = new THREE.Clock();

  function frame() {
    requestAnimationFrame(frame);
    if (!inView || document.hidden) return;

    const t = clock.getElapsedTime();
    pointer.x += (pointer.tx - pointer.x) * 0.065;
    pointer.y += (pointer.ty - pointer.y) * 0.065;
    ripple *= 0.945;

    const pos = planeGeo.attributes.position;
    const arr = pos.array;
    const mx = pointer.x * 8.5;
    const mz = -pointer.y * 5.0;

    for (let i = 0; i < pos.count; i++) {
      const ix = i * 3;
      const bx = basePos[ix];
      const bz = basePos[ix + 2];

      let y = Math.sin(bx * 0.44 + t * 0.85) * 0.36 + Math.cos(bz * 0.52 - t * 0.65) * 0.34;
      y += Math.sin((bx + bz) * 0.28 + t * 0.45) * 0.22;

      // Cursor gravity elevation ridge
      const dx = bx - mx;
      const dz = bz - mz;
      const d2 = dx * dx + dz * dz;
      y += Math.exp(-d2 * 0.11) * 1.18;

      // Expanding click shockwave contour
      if (ripple > 0.012) {
        const rdx = bx - rippleX;
        const rdz = bz - rippleZ;
        const dist = Math.sqrt(rdx * rdx + rdz * rdz);
        y += Math.sin(dist * 2.2 - (1 - ripple) * 15.0) * ripple * 0.46 * Math.exp(-dist * 0.18);
      }

      arr[ix + 1] = y;
    }
    pos.needsUpdate = true;

    const dp = dustGeo.attributes.position.array;
    for (let i = 0; i < dustCount; i++) {
      const s = dustSeeds[i];
      const wave = Math.sin(s.x * 0.44 + t * 0.85) * 0.36 + Math.cos(s.z * 0.52 - t * 0.65) * 0.34;
      dp[i * 3 + 1] = -1.4 + wave + s.lift + Math.sin(t * 1.3 + s.ph) * 0.22;
    }
    dustGeo.attributes.position.needsUpdate = true;

    // Gentle parallax + scroll flyover glide
    camera.position.x = pointer.x * 0.65;
    camera.position.y = 2.5 + pointer.y * 0.28 - scrollProgress * 0.85;
    camera.position.z = 9.2 - scrollProgress * 2.4;
    camera.lookAt(0.3, -0.55 - scrollProgress * 0.35, 0);

    renderer.render(scene, camera);
  }

  frame();
})();
