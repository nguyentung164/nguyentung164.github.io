/* ==========================================================================
   tungOS Sequoia — Window Manager, Apps, Dock, Control Center & Spotlight
   ========================================================================== */
(() => {
  const dataEl = document.getElementById("tungos-data");
  if (!dataEl) return;
  const DATA = JSON.parse(dataEl.textContent);

  const root = document.documentElement;
  const screenEl = document.getElementById("macScreen");
  const desktopEl = document.getElementById("macDesktop");
  const activeAppLabel = document.getElementById("mbActiveApp");

  const APP_TITLES = {
    portfolio: "Portfolio",
    terminal: "Terminal",
    notes: "Notes",
    activity: "Activity Monitor",
    about: "About This Mac"
  };

  /* ── Theme & Wallpaper Persistence ── */
  let currentTheme = root.getAttribute("data-theme") || "dark";
  let currentWp = localStorage.getItem("tungos_wp") || "yosemite";
  let widgetsVisible = true;

  function applyTheme(t) {
    currentTheme = t === "light" ? "light" : "dark";
    root.setAttribute("data-theme", currentTheme);
    try { localStorage.setItem("theme", currentTheme); } catch {}
    document.getElementById("ccDarkBtn")?.classList.toggle("active", currentTheme === "dark");
    document.getElementById("ccLightBtn")?.classList.toggle("active", currentTheme === "light");
  }

  function applyWallpaper(name) {
    const valid = ["yosemite", "sequoia", "mono", "studio"];
    currentWp = valid.includes(name) ? name : "yosemite";
    try { localStorage.setItem("tungos_wp", currentWp); } catch {}
    document.querySelectorAll(".mac-wp").forEach(img => {
      img.classList.toggle("active", img.dataset.wp === currentWp);
    });
    document.querySelectorAll(".cc-wp-btn").forEach(btn => {
      btn.classList.toggle("active", btn.dataset.wp === currentWp);
    });
  }

  applyTheme(currentTheme);
  applyWallpaper(currentWp);

  /* ── Live UTC+7 macOS Menu Bar & Widget Clocks ── */
  const DAYS = ["Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"];
  const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"];
  function updateClocks() {
    const now = new Date();
    const vn = new Date(now.getTime() + (now.getTimezoneOffset() + 420) * 60000);
    const hh = String(vn.getHours()).padStart(2, "0");
    const mm = String(vn.getMinutes()).padStart(2, "0");
    const clockStr = `${DAYS[vn.getDay()]} ${MONTHS[vn.getMonth()]} ${vn.getDate()}  ${hh}:${mm}`;
    const mbClock = document.getElementById("mbClock");
    const wClock = document.getElementById("widgetClock");
    const wDate = document.getElementById("widgetDate");
    if (mbClock) mbClock.textContent = clockStr;
    if (wClock) wClock.textContent = `${hh}:${mm}`;
    if (wDate) wDate.textContent = `${DAYS[vn.getDay()]}, ${MONTHS[vn.getMonth()]} ${vn.getDate()} · UTC+7`;
  }
  updateClocks();
  setInterval(updateClocks, 15000);

  /* ── Responsive Initial Window Layout ── */
  let topZ = 24;
  let focusedApp = "portfolio";

  function layoutDefaultWindows() {
    const w = desktopEl.clientWidth || 1200;
    const h = desktopEl.clientHeight || 680;
    const compact = w < 980;
    const mobile = w <= 680;

    const pf = document.getElementById("win-portfolio");
    const tm = document.getElementById("win-terminal");
    const nt = document.getElementById("win-notes");
    const ac = document.getElementById("win-activity");
    const ab = document.getElementById("win-about");

    if (mobile) {
      [pf, tm, nt, ac, ab].forEach(el => {
        el.classList.remove("win-max");
        el.classList.add("win-hidden");
      });
      pf.classList.remove("win-hidden");
      focusApp("portfolio");
      return;
    }

    if (compact) {
      setWinRect(pf, 14, 14, Math.min(454, w - 248), Math.min(436, h - 92));
      setWinRect(tm, Math.max(160, w - 372), Math.max(238, h - 310), 358, 232);
      setWinRect(nt, 36, 20, Math.min(600, w - 72), Math.min(430, h - 98));
      setWinRect(ac, 96, 26, Math.min(480, w - 140), Math.min(390, h - 102));
      setWinRect(ab, Math.round((w - 310) / 2), Math.max(24, Math.round((h - 336) / 2) - 14), 310, 326);
    } else {
      const pfW = Math.min(578, Math.round(w * 0.45));
      const pfH = Math.min(452, h - 104);
      const tmW = Math.min(420, Math.max(360, w - pfW - 280));
      const tmX = Math.min(w - tmW - 242, pfW + 44);
      setWinRect(pf, 28, 22, pfW, pfH);
      setWinRect(tm, Math.max(pfW + 40, tmX), Math.max(198, h - 352), tmW, 272);
      setWinRect(nt, Math.round((w - Math.min(720, w - 160)) / 2), 34, Math.min(720, w - 160), Math.min(490, h - 116));
      setWinRect(ac, Math.round((w - 530) / 2) + 30, 48, 530, Math.min(440, h - 120));
      setWinRect(ab, Math.round((w - 330) / 2), Math.max(40, Math.round((h - 350) / 2) - 18), 330, 342);
    }

    pf.classList.remove("win-hidden", "win-max");
    tm.classList.remove("win-hidden", "win-max");
    nt.classList.add("win-hidden");
    ac.classList.add("win-hidden");
    ab.classList.add("win-hidden");
    focusApp("portfolio", { silent: true });
    if (compact) {
      focusApp("terminal", { silent: true });
      document.getElementById("termInput")?.blur();
    }
  }

  function setWinRect(el, x, y, w, h) {
    if (!el) return;
    el.style.left = Math.max(8, Math.round(x)) + "px";
    el.style.top = Math.max(8, Math.round(y)) + "px";
    el.style.width = Math.round(w) + "px";
    el.style.height = Math.round(h) + "px";
  }

  function focusApp(id, opts = {}) {
    const win = document.getElementById("win-" + id);
    if (!win) return;
    const isMobile = (desktopEl.clientWidth || window.innerWidth) <= 680;
    if (isMobile) {
      document.querySelectorAll(".mac-win").forEach(w => {
        if (w !== win) w.classList.add("win-hidden");
      });
    }
    const wasHidden = win.classList.contains("win-hidden");
    win.classList.remove("win-hidden");
    topZ += 1;
    win.style.zIndex = topZ;
    focusedApp = id;
    document.querySelectorAll(".mac-win").forEach(w => w.classList.toggle("focused", w === win));
    if (activeAppLabel) activeAppLabel.textContent = APP_TITLES[id] || "tungOS";

    if (wasHidden && !opts.silent) {
      const dockBtn = document.querySelector(`.dock-item[data-app="${id}"]`);
      if (dockBtn) {
        dockBtn.classList.remove("bouncing");
        void dockBtn.offsetWidth;
        dockBtn.classList.add("bouncing");
      }
    }
    syncDock();
    if (id === "terminal" && !isMobile) {
      setTimeout(() => document.getElementById("termInput")?.focus(), 40);
    }
  }

  function closeApp(id) {
    const win = document.getElementById("win-" + id);
    if (!win) return;
    win.classList.add("win-hidden");
    win.classList.remove("focused", "win-max");
    syncDock();
    const visible = [...document.querySelectorAll(".mac-win:not(.win-hidden)")]
      .sort((a, b) => Number(b.style.zIndex || 0) - Number(a.style.zIndex || 0));
    if (visible[0]) {
      focusApp(visible[0].dataset.win, { silent: true });
    } else if (activeAppLabel) {
      activeAppLabel.textContent = "Finder";
    }
  }

  function toggleZoom(id) {
    const win = document.getElementById("win-" + id);
    if (!win) return;
    focusApp(id, { silent: true });
    win.classList.toggle("win-max");
  }

  function tileWindows() {
    const w = desktopEl.clientWidth || 1000;
    const h = desktopEl.clientHeight || 600;
    const visible = [...document.querySelectorAll(".mac-win:not(.win-hidden)")];
    if (!visible.length) { focusApp("portfolio"); focusApp("terminal"); return tileWindows(); }
    const pad = 12, dockH = 74;
    const count = Math.min(visible.length, 2);
    const eachW = Math.floor((w - pad * (count + 1)) / count);
    visible.slice(0, count).forEach((win, i) => {
      win.classList.remove("win-max");
      setWinRect(win, pad + i * (eachW + pad), pad, eachW, h - dockH - pad);
    });
  }

  function syncDock() {
    document.querySelectorAll(".dock-item[data-app]").forEach(btn => {
      const win = document.getElementById("win-" + btn.dataset.app);
      btn.classList.toggle("running", Boolean(win && !win.classList.contains("win-hidden")));
    });
  }

  /* ── Window Pointer Drag, Resize & Traffic Light Bindings ── */
  document.querySelectorAll(".mac-win").forEach(win => {
    win.addEventListener("pointerdown", () => focusApp(win.dataset.win, { silent: true }));
  });

  document.querySelectorAll(".tl-close, .tl-min").forEach(btn => {
    btn.addEventListener("click", e => { e.stopPropagation(); closeApp(btn.dataset.target); });
  });
  document.querySelectorAll(".tl-zoom").forEach(btn => {
    btn.addEventListener("click", e => { e.stopPropagation(); toggleZoom(btn.dataset.target); });
  });

  let drag = null;
  document.querySelectorAll(".mac-titlebar").forEach(bar => {
    bar.addEventListener("dblclick", e => {
      if (e.target.closest("button")) return;
      toggleZoom(bar.dataset.drag);
    });
    bar.addEventListener("pointerdown", e => {
      if (e.target.closest("button")) return;
      const win = document.getElementById("win-" + bar.dataset.drag);
      if (!win || win.classList.contains("win-max")) return;
      focusApp(win.dataset.win, { silent: true });
      drag = {
        mode: "move",
        win,
        sx: e.clientX, sy: e.clientY,
        ol: win.offsetLeft, ot: win.offsetTop
      };
      bar.setPointerCapture(e.pointerId);
    });
    bar.addEventListener("pointermove", e => {
      if (!drag || drag.mode !== "move") return;
      const dx = e.clientX - drag.sx;
      const dy = e.clientY - drag.sy;
      const maxX = Math.max(0, desktopEl.clientWidth - 96);
      const maxY = Math.max(0, desktopEl.clientHeight - 54);
      drag.win.style.left = Math.min(maxX, Math.max(-drag.win.offsetWidth + 96, drag.ol + dx)) + "px";
      drag.win.style.top  = Math.min(maxY, Math.max(0, drag.ot + dy)) + "px";
    });
    bar.addEventListener("pointerup", () => { drag = null; });
  });

  document.querySelectorAll(".mac-resize").forEach(grip => {
    grip.addEventListener("pointerdown", e => {
      e.stopPropagation();
      const win = document.getElementById("win-" + grip.dataset.resize);
      if (!win) return;
      win.classList.remove("win-max");
      focusApp(win.dataset.win, { silent: true });
      drag = {
        mode: "resize",
        win,
        sx: e.clientX, sy: e.clientY,
        ow: win.offsetWidth, oh: win.offsetHeight
      };
      grip.setPointerCapture(e.pointerId);
    });
    grip.addEventListener("pointermove", e => {
      if (!drag || drag.mode !== "resize") return;
      const nw = Math.max(290, Math.min(desktopEl.clientWidth - drag.win.offsetLeft - 8, drag.ow + (e.clientX - drag.sx)));
      const nh = Math.max(220, Math.min(desktopEl.clientHeight - drag.win.offsetTop - 72, drag.oh + (e.clientY - drag.sy)));
      drag.win.style.width = nw + "px";
      drag.win.style.height = nh + "px";
    });
    grip.addEventListener("pointerup", () => { drag = null; });
  });

  /* ── Dock Launch + Parabolic macOS Magnification ── */
  const dockEl = document.getElementById("macDock");
  const dockItems = [...dockEl.querySelectorAll(".dock-item")];

  dockItems.forEach(btn => {
    if (btn.dataset.app) {
      btn.addEventListener("click", () => {
        const id = btn.dataset.app;
        const win = document.getElementById("win-" + id);
        if (win && !win.classList.contains("win-hidden") && win.classList.contains("focused")) {
          closeApp(id);
        } else {
          focusApp(id);
        }
      });
    }
  });

  dockEl.addEventListener("pointermove", e => {
    if (window.innerWidth <= 680) return;
    dockItems.forEach(item => {
      const r = item.getBoundingClientRect();
      const center = r.left + r.width / 2;
      const dist = Math.abs(e.clientX - center);
      const maxD = 128;
      const t = Math.max(0, 1 - dist / maxD);
      const scale = 1 + Math.sin(t * Math.PI * 0.5) * 0.34;
      const lift = Math.sin(t * Math.PI * 0.5) * 9;
      item.style.transform = `translateY(${-lift.toFixed(1)}px) scale(${scale.toFixed(3)})`;
    });
  });
  dockEl.addEventListener("pointerleave", () => {
    dockItems.forEach(item => { item.style.transform = ""; });
  });

  /* ── Menu Bar Dropdowns, Control Center & Desktop Context Menu ── */
  const ccEl = document.getElementById("macCC");
  const ctxMenu = document.getElementById("macCtxMenu");

  function closePopovers() {
    document.querySelectorAll(".mac-menu-pop").forEach(m => m.classList.remove("open"));
    document.querySelectorAll(".mb-btn").forEach(b => b.classList.remove("open"));
    ccEl?.classList.remove("open");
    ctxMenu?.classList.remove("open");
  }

  document.querySelectorAll("[data-menu]").forEach(btn => {
    btn.addEventListener("click", e => {
      e.stopPropagation();
      const pop = document.getElementById("menu-" + btn.dataset.menu);
      const wasOpen = pop?.classList.contains("open");
      closePopovers();
      if (pop && !wasOpen) {
        const r = btn.getBoundingClientRect();
        const sr = screenEl.getBoundingClientRect();
        pop.style.left = Math.max(6, Math.round(r.left - sr.left)) + "px";
        pop.classList.add("open");
        btn.classList.add("open");
      }
    });
  });

  document.getElementById("mbCCBtn")?.addEventListener("click", e => {
    e.stopPropagation();
    const wasOpen = ccEl.classList.contains("open");
    closePopovers();
    if (!wasOpen) {
      ccEl.classList.add("open");
      document.getElementById("mbCCBtn").classList.add("open");
    }
  });

  screenEl.addEventListener("click", e => {
    if (!e.target.closest(".mac-menu-pop") && !e.target.closest(".mac-cc") && !e.target.closest(".mac-menubar")) {
      closePopovers();
    }
  });

  desktopEl.addEventListener("contextmenu", e => {
    if (e.target.closest(".mac-win") || e.target.closest(".mac-dock")) return;
    e.preventDefault();
    closePopovers();
    const sr = screenEl.getBoundingClientRect();
    const x = Math.min(sr.width - 224, Math.max(8, e.clientX - sr.left));
    const y = Math.min(sr.height - 220, Math.max(32, e.clientY - sr.top));
    ctxMenu.style.left = x + "px";
    ctxMenu.style.top = y + "px";
    ctxMenu.classList.add("open");
  });

  // Wire menu & context actions
  document.querySelectorAll("[data-action]").forEach(el => {
    el.addEventListener("click", () => {
      const act = el.dataset.action;
      closePopovers();
      if (act.startsWith("open:")) focusApp(act.slice(5));
      else if (act === "tile") tileWindows();
      else if (act === "reset") layoutDefaultWindows();
      else if (act === "close-all") ["portfolio", "terminal", "notes", "activity", "about"].forEach(closeApp);
      else if (act === "toggle-theme") applyTheme(currentTheme === "dark" ? "light" : "dark");
      else if (act === "next-wp") {
        const order = ["yosemite", "sequoia", "mono", "studio"];
        applyWallpaper(order[(order.indexOf(currentWp) + 1) % order.length]);
      } else if (act === "spotlight") openSpotlight();
    });
  });

  // Control Center controls
  document.getElementById("ccDarkBtn")?.addEventListener("click", () => applyTheme("dark"));
  document.getElementById("ccLightBtn")?.addEventListener("click", () => applyTheme("light"));
  document.querySelectorAll(".cc-wp-btn").forEach(btn => {
    btn.addEventListener("click", () => applyWallpaper(btn.dataset.wp));
  });
  document.getElementById("ccWidgetsBtn")?.addEventListener("click", () => {
    widgetsVisible = !widgetsVisible;
    document.getElementById("macWidgets")?.classList.toggle("hidden-widgets", !widgetsVisible);
    document.getElementById("ccWidgetsBtn").classList.toggle("active", widgetsVisible);
  });

  // Ambient Focus Rain Web Audio
  let audioCtx = null, rainOn = false;
  function toggleRainAudio() {
    const btn = document.getElementById("ccRainBtn");
    if (!rainOn) {
      const AC = window.AudioContext || window.webkitAudioContext;
      if (!AC) return;
      if (!audioCtx) {
        audioCtx = new AC();
        const buf = audioCtx.createBuffer(1, audioCtx.sampleRate * 2, audioCtx.sampleRate);
        const ch = buf.getChannelData(0);
        let last = 0;
        for (let i = 0; i < ch.length; i++) {
          const w = Math.random() * 2 - 1;
          ch[i] = ((last + 0.025 * w) / 1.025) * 2.2;
          last = ch[i] / 2.2;
        }
        const src = audioCtx.createBufferSource();
        src.buffer = buf; src.loop = true;
        const filt = audioCtx.createBiquadFilter();
        filt.type = "lowpass"; filt.frequency.value = 560;
        const gain = audioCtx.createGain();
        gain.gain.value = 0.07;
        src.connect(filt); filt.connect(gain); gain.connect(audioCtx.destination);
        src.start();
      } else {
        audioCtx.resume();
      }
      rainOn = true;
    } else {
      if (audioCtx) audioCtx.suspend();
      rainOn = false;
    }
    btn?.classList.toggle("active", rainOn);
  }
  document.getElementById("ccRainBtn")?.addEventListener("click", toggleRainAudio);

  // Desktop Icons & Widgets click triggers
  document.querySelectorAll("[data-launch]").forEach(el => {
    el.addEventListener("click", () => focusApp(el.dataset.launch));
  });

  /* ====================================================================
     APP 1: PORTFOLIO.APP (Sidebar + Detail Inspector + Mini UI Preview)
  ==================================================================== */
  const pfMain = document.getElementById("pfMain");
  const pfSideBtns = [...document.querySelectorAll(".sb-item[data-cat]")];
  let pfCat = "all";
  let pfSelected = null;

  const PREVIEWS = {
    "gamevault": "DRIVES [C: 42 · D: 118 · E: 64]  │  FRAME 4.2ms (120FPS)\n• Anno 1800          84 GB   [UPDATE v18.4]\n• Cyberpunk 2077    104 GB   [PATCH 2.21]\n• Football Manager   12 GB   [SYNCED]",
    "honey-badger": "SVN r4812 ↔ WORKING COPY  │  SPOTBUGS + AI REVIEW\n- return client.fetch(id).getBody();\n+ var res = client.fetch(id);\n+ return res != null ? res.getBody() : Optional.empty();\n✓ AI Review: Guard added · 0 critical issues",
    "Multi-Game-Localization-Tool": "TAURI v2 + PYTHON + GEMINI  │  TOKEN GUARD 100%\nUI_TRADE_01 │ Ship {qty} tons → Chuyển {qty} tấn   ✓ OK\nMATCH_GOAL  │ Minute {min}'   → Phút {min}'        ✓ OK"
  };

  function esc(s) {
    return String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/>/g, "&gt;").replace(/"/g, "&quot;");
  }

  function renderPortfolio() {
    if (!pfMain) return;
    if (pfSelected) {
      const p = DATA.projects.find(x => x.repo === pfSelected);
      if (!p) { pfSelected = null; return renderPortfolio(); }
      const preview = PREVIEWS[p.repo] || "";
      pfMain.innerHTML = `
        <div class="pf-head">
          <button type="button" class="mac-btn" id="pfBackBtn">← All Apps</button>
          <span class="pf-badge">${esc(p.tag)} · ${p.releases} releases</span>
        </div>
        <div style="margin-top:4px;">
          <h2 style="font-size:17px;margin-bottom:4px;">${esc(p.name)}</h2>
          <p class="pf-desc" style="margin-bottom:5px;">${esc(p.en)}</p>
          <p class="pf-desc" style="opacity:.82;">${esc(p.vi)}</p>
          <div class="pf-tags">${p.stack.map(s => `<span class="pf-tag">${esc(s)}</span>`).join("")}</div>
          ${preview ? `<pre class="pf-preview-box">${esc(preview)}</pre>` : ""}
          <div class="pf-detail-actions">
            <a class="mac-btn mac-btn-primary" href="${esc(p.release_url)}" target="_blank" rel="noopener noreferrer">Download ${esc(p.tag)} ↓</a>
            <a class="mac-btn" href="${esc(p.repo_url)}" target="_blank" rel="noopener noreferrer">View Source on GitHub ↗</a>
          </div>
        </div>`;
      document.getElementById("pfBackBtn")?.addEventListener("click", () => { pfSelected = null; renderPortfolio(); });
      return;
    }

    const items = pfCat === "community"
      ? []
      : DATA.projects.filter(p => pfCat === "all" || p.categories.includes(pfCat));

    const titles = {
      all: ["Shipped Applications", "Cross-platform desktop apps & tooling (Win · macOS · Linux)"],
      desktop: ["Rust & Native Desktop", "GPU-accelerated & native local-first software"],
      tooling: ["Developer Tooling", "SVN / Git workflows, static analysis & AI diff review"],
      ai: ["AI & Localization", "Structured Gemini translation with token safety"],
      community: ["Community Vietnamese Packs", "Open-source game localization releases"]
    };
    const [heading, sub] = titles[pfCat] || titles.all;

    let htmlStr = `
      <div class="pf-head">
        <div>
          <h2>${heading}</h2>
          <div class="pf-sub">${sub}</div>
        </div>
        <span class="mono" style="font-size:10px;color:var(--mac-fg-3);">${DATA.telemetry.total_releases} RELEASES</span>
      </div>`;

    items.forEach(p => {
      htmlStr += `
        <div class="pf-card" data-open-proj="${esc(p.repo)}">
          <div class="pf-card-top">
            <span class="pf-app-title">${esc(p.name)}</span>
            <span class="pf-badge">${esc(p.tag)}</span>
          </div>
          <div class="pf-desc">${esc(p.en)}</div>
          <div class="pf-tags">${p.stack.map(s => `<span class="pf-tag">${esc(s)}</span>`).join("")}</div>
        </div>`;
    });

    if (pfCat === "all" || pfCat === "community") {
      htmlStr += `
        <div class="pf-card" style="cursor:default;">
          <div class="pf-card-top">
            <span class="pf-app-title">Community Vietnamese Packs</span>
            <span class="pf-badge">Open Source</span>
          </div>
          <div class="pf-desc">Maintained Vietnamese localization packs with automated placeholder checks.</div>
          <div class="pf-detail-actions" style="margin-top:8px;">
            ${DATA.community_packs.map(c => `<a class="mac-btn" href="${esc(c.url)}" target="_blank" rel="noopener noreferrer">${esc(c.label)} ↗</a>`).join("")}
          </div>
        </div>`;
    }

    pfMain.innerHTML = htmlStr;
    pfMain.querySelectorAll("[data-open-proj]").forEach(card => {
      card.addEventListener("click", () => { pfSelected = card.dataset.openProj; renderPortfolio(); });
    });
  }

  pfSideBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      pfCat = btn.dataset.cat;
      pfSelected = null;
      pfSideBtns.forEach(b => b.classList.toggle("active", b === btn));
      renderPortfolio();
    });
  });
  renderPortfolio();

  /* ====================================================================
     APP 2: NOTES.APP (Apple Notes Full Markdown Reader + Search)
  ==================================================================== */
  const notesListEl = document.getElementById("notesList");
  const notesReaderEl = document.getElementById("notesReader");
  const notesSearchEl = document.getElementById("notesSearch");
  let activeSlug = DATA.posts[0]?.slug || "";

  function renderNotesList(query = "") {
    if (!notesListEl) return;
    const q = query.trim().toLowerCase();
    const list = DATA.posts.filter(p => !q || (p.title + " " + p.summary + " " + p.tags.join(" ")).toLowerCase().includes(q));
    if (!list.length) {
      notesListEl.innerHTML = `<div style="padding:10px;font-size:11px;color:var(--mac-fg-3);">No matching notes.</div>`;
      return;
    }
    if (!list.some(p => p.slug === activeSlug)) activeSlug = list[0].slug;
    notesListEl.innerHTML = list.map(p => `
      <button type="button" class="note-list-btn ${p.slug === activeSlug ? "active" : ""}" data-slug="${esc(p.slug)}">
        <span class="nl-title">${esc(p.title)}</span>
        <span class="nl-meta">${esc(p.date)} · ${p.read_mins}m</span>
      </button>`).join("");
    notesListEl.querySelectorAll(".note-list-btn").forEach(btn => {
      btn.addEventListener("click", () => openNote(btn.dataset.slug));
    });
    renderActiveNote();
  }

  function renderActiveNote() {
    const post = DATA.posts.find(p => p.slug === activeSlug) || DATA.posts[0];
    if (!post || !notesReaderEl) return;
    const standaloneHref = DATA.is_preview ? `https://nguyentung164.github.io/blog/${post.slug}/` : `blog/${post.slug}/`;
    notesReaderEl.innerHTML = `
      <div class="nr-head">
        <span class="nr-meta">${esc(post.date)} · ${post.read_mins} min read · ${post.tags.map(t => "#" + t).join(" ")}</span>
        <a class="mac-btn" style="padding:3px 8px;font-size:10.5px;" href="${esc(standaloneHref)}" ${DATA.is_preview ? 'target="_blank" rel="noopener noreferrer"' : ""}>Permalink ↗</a>
      </div>
      <h2 class="nr-title">${esc(post.title)}</h2>
      <div class="nr-prose">${post.body_html}</div>`;
    notesReaderEl.querySelectorAll(".copy-btn").forEach(btn => {
      btn.addEventListener("click", () => {
        const code = btn.closest(".code-block")?.querySelector("code")?.textContent || "";
        navigator.clipboard?.writeText(code).catch(() => {});
        btn.textContent = "COPIED";
        setTimeout(() => { btn.textContent = "COPY"; }, 1200);
      });
    });
  }

  function openNote(slug) {
    activeSlug = slug;
    renderNotesList(notesSearchEl?.value || "");
    focusApp("notes");
  }

  notesSearchEl?.addEventListener("input", () => renderNotesList(notesSearchEl.value));
  renderNotesList("");

  /* ====================================================================
     APP 3: ACTIVITY MONITOR & DESKTOP MATRIX WIDGET
  ==================================================================== */
  function buildMatrixHTML(matrix) {
    const maxV = Math.max(1, ...matrix.flatMap(([, row]) => row));
    return `<div class="act-matrix">${matrix.map(([label, row]) => `
      <div class="act-row">
        <span class="act-lbl">${esc(label)}</span>
        ${row.map(v => {
          const lvl = v === 0 ? "" : v >= maxV * 0.65 ? "l3" : v >= maxV * 0.28 ? "l2" : "l1";
          return `<span class="act-dot ${lvl}" title="${esc(label)}: ${v}"></span>`;
        }).join("")}
      </div>`).join("")}</div>`;
  }

  const matrixHTML = buildMatrixHTML(DATA.telemetry.proj_matrix);
  const wMat = document.getElementById("widgetMatrix");
  const amMat = document.getElementById("amMatrix");
  if (wMat) wMat.innerHTML = matrixHTML;
  if (amMat) amMat.innerHTML = matrixHTML;

  // 24h Coding Hours SVG Chart
  (function drawHours() {
    const svg = document.getElementById("amHoursSvg");
    if (!svg) return;
    const hrs = DATA.telemetry.hours_24;
    const maxV = Math.max(1, ...hrs);
    let peakI = 1;
    hrs.forEach((v, i) => { if (v > hrs[peakI]) peakI = i; });
    const barW = 12, gap = 6.5, baseY = 64;
    let out = `<line x1="0" y1="${baseY}" x2="450" y2="${baseY}" stroke="currentColor" stroke-opacity="0.16" stroke-width="1"/>`;
    hrs.forEach((v, i) => {
      const h = Math.max(2, (v / maxV) * 52);
      const x = i * (barW + gap) + 4;
      const isPeak = i === peakI;
      out += `<rect x="${x.toFixed(1)}" y="${(baseY - h).toFixed(1)}" width="${barW}" height="${h.toFixed(1)}" rx="3" fill="${isPeak ? "var(--mac-accent)" : "currentColor"}" fill-opacity="${isPeak ? 0.95 : (0.22 + (v / maxV) * 0.45).toFixed(2)}"/>`;
      if (i % 4 === 0) {
        out += `<text x="${(x + barW / 2).toFixed(1)}" y="78" text-anchor="middle" font-size="9" font-family="ui-monospace,monospace" fill="currentColor" fill-opacity="0.52">${String(i).padStart(2, "0")}h</text>`;
      }
    });
    svg.innerHTML = out;
  })();

  /* ====================================================================
     APP 4: TERMINAL.APP (Real Interactive ZSH Shell)
  ==================================================================== */
  const termOut = document.getElementById("termOut");
  const termInput = document.getElementById("termInput");
  const history = [];
  let hIdx = 0;

  function tPrint(text, cls = "") {
    if (!termOut) return;
    const div = document.createElement("div");
    div.className = "t-line " + cls;
    div.textContent = text;
    termOut.appendChild(div);
    termOut.scrollTop = termOut.scrollHeight;
  }

  function execCmd(raw) {
    const cmd = raw.trim();
    if (!cmd) return;
    history.push(cmd);
    hIdx = history.length;
    tPrint(`tung@macbook-164 ~ % ${cmd}`, "t-accent");

    const parts = cmd.split(/\s+/);
    const base = parts[0].toLowerCase();
    const arg = (parts[1] || "").toLowerCase();

    if (base === "help") {
      tPrint("neofetch · projects · notes · whoami · cat bio.txt", "t-dim");
      tPrint("open <portfolio|notes|activity|about>", "t-dim");
      tPrint("wallpaper <yosemite|sequoia|mono|studio> · theme <dark|light> · rain · clear", "t-dim");
    } else if (base === "neofetch") {
      tPrint(" [164]  tung@tungOS Sequoia 1.64", "t-ok");
      tPrint(" -----  Stack   : Rust · GPUI · Tauri · TS", "t-dim");
      tPrint(`        Shipped : ${DATA.telemetry.total_releases} releases · ${DATA.telemetry.total_commits} commits`, "t-dim");
      tPrint("        Target  : Win · macOS · Linux (UTC+7)", "t-dim");
    } else if (base === "whoami") {
      tPrint("Tùng (@nguyentung164) — Native Desktop & Dev Tooling Engineer");
    } else if (base === "cat" && arg.includes("bio")) {
      tPrint("Local-first native desktop apps, SVN/Git review tools, and placeholder-safe AI localization since 2017.", "t-dim");
    } else if (base === "projects" || base === "ls") {
      DATA.projects.forEach(p => tPrint(`• ${p.name.padEnd(28, " ")} ${p.tag}`, "t-dim"));
    } else if (base === "notes") {
      DATA.posts.forEach(p => tPrint(`• ${p.date}  ${p.slug}.md`, "t-dim"));
    } else if (base === "open") {
      const map = { portfolio: "portfolio", notes: "notes", activity: "activity", telemetry: "activity", about: "about" };
      if (map[arg]) { focusApp(map[arg]); tPrint(`→ launched ${APP_TITLES[map[arg]]}`, "t-ok"); }
      else tPrint("usage: open <portfolio|notes|activity|about>", "t-dim");
    } else if (base === "theme") {
      if (arg === "light" || arg === "dark") { applyTheme(arg); tPrint(`→ appearance: ${arg}`, "t-ok"); }
      else { applyTheme(currentTheme === "dark" ? "light" : "dark"); tPrint(`→ appearance: ${currentTheme}`, "t-ok"); }
    } else if (base === "wallpaper" || base === "wp") {
      if (["yosemite", "sequoia", "mono", "studio"].includes(arg)) {
        applyWallpaper(arg); tPrint(`→ wallpaper: ${arg}`, "t-ok");
      } else {
        tPrint("wallpapers: yosemite | sequoia | mono | studio", "t-dim");
      }
    } else if (base === "rain") {
      toggleRainAudio();
      tPrint(`→ ambient rain: ${rainOn ? "on" : "muted"}`, "t-ok");
    } else if (base === "clear") {
      termOut.innerHTML = "";
    } else {
      tPrint(`zsh: command not found: ${base}  (run 'help')`, "t-dim");
    }
  }

  tPrint("Last login: 01:00 on ttys001 — tungOS Sequoia", "t-dim");
  execCmd("neofetch");

  document.getElementById("termForm")?.addEventListener("submit", e => {
    e.preventDefault();
    execCmd(termInput.value);
    termInput.value = "";
  });
  termInput?.addEventListener("keydown", e => {
    if (e.key === "ArrowUp" && hIdx > 0) {
      e.preventDefault(); hIdx -= 1; termInput.value = history[hIdx] || "";
    } else if (e.key === "ArrowDown") {
      e.preventDefault(); hIdx = Math.min(history.length, hIdx + 1); termInput.value = history[hIdx] || "";
    }
  });
  document.querySelectorAll(".term-chip").forEach(btn => {
    btn.addEventListener("click", () => execCmd(btn.dataset.cmd));
  });

  /* ====================================================================
     SPOTLIGHT SEARCH (⌘K)
  ==================================================================== */
  const spotOverlay = document.getElementById("macSpotOverlay");
  const spotInput = document.getElementById("spotInput");
  const spotResults = document.getElementById("spotResults");
  let spotIdx = 0;
  let spotHits = [];

  function buildSpotCatalog() {
    const list = [
      { label: "Portfolio — Shipped Applications", meta: "APP", run: () => focusApp("portfolio") },
      { label: "Notes — Engineering Markdown Journal", meta: "APP", run: () => focusApp("notes") },
      { label: "Terminal — Interactive Shell", meta: "APP", run: () => focusApp("terminal") },
      { label: "Activity Monitor — GitHub Telemetry", meta: "APP", run: () => focusApp("activity") },
      { label: "About This Mac — Tùng (164)", meta: "SYSTEM", run: () => focusApp("about") },
      { label: "Toggle Dark / Light Appearance", meta: "APPEARANCE", run: () => applyTheme(currentTheme === "dark" ? "light" : "dark") },
      { label: "Wallpaper: Yosemite Half Dome", meta: "WALLPAPER", run: () => applyWallpaper("yosemite") },
      { label: "Wallpaper: Sequoia Misty Peaks", meta: "WALLPAPER", run: () => applyWallpaper("sequoia") },
      { label: "Wallpaper: Monochrome Ridge", meta: "WALLPAPER", run: () => applyWallpaper("mono") },
      { label: "Wallpaper: Studio 164 Desk", meta: "WALLPAPER", run: () => applyWallpaper("studio") },
      { label: "Tile Open Windows Side-by-Side", meta: "WINDOW", run: tileWindows }
    ];
    DATA.projects.forEach(p => {
      list.push({
        label: `${p.name} (${p.tag})`,
        meta: "PROJECT",
        run: () => { pfSelected = p.repo; renderPortfolio(); focusApp("portfolio"); }
      });
    });
    DATA.posts.forEach(n => {
      list.push({
        label: n.title,
        meta: "NOTE",
        run: () => openNote(n.slug)
      });
    });
    return list;
  }

  const SPOT_ITEMS = buildSpotCatalog();

  function renderSpot(q = "") {
    const lc = q.trim().toLowerCase();
    spotHits = SPOT_ITEMS.filter(it => !lc || (it.label + " " + it.meta).toLowerCase().includes(lc)).slice(0, 9);
    spotIdx = 0;
    spotResults.innerHTML = spotHits.map((it, i) => `
      <button type="button" class="spot-row ${i === 0 ? "sel" : ""}" data-si="${i}">
        <span>${esc(it.label)}</span>
        <span class="spot-meta">${esc(it.meta)}</span>
      </button>`).join("");
    spotResults.querySelectorAll(".spot-row").forEach(btn => {
      btn.addEventListener("click", () => {
        spotHits[Number(btn.dataset.si)]?.run();
        closeSpotlight();
      });
    });
  }

  function openSpotlight() {
    closePopovers();
    spotOverlay.classList.add("open");
    spotInput.value = "";
    renderSpot("");
    setTimeout(() => spotInput.focus(), 30);
  }
  function closeSpotlight() {
    spotOverlay.classList.remove("open");
  }

  document.getElementById("mbSpotBtn")?.addEventListener("click", openSpotlight);
  document.getElementById("dockSpotBtn")?.addEventListener("click", openSpotlight);
  spotInput?.addEventListener("input", () => renderSpot(spotInput.value));
  spotInput?.addEventListener("keydown", e => {
    if (e.key === "ArrowDown") {
      e.preventDefault();
      spotIdx = (spotIdx + 1) % Math.max(1, spotHits.length);
      spotResults.querySelectorAll(".spot-row").forEach((r, i) => r.classList.toggle("sel", i === spotIdx));
    } else if (e.key === "ArrowUp") {
      e.preventDefault();
      spotIdx = (spotIdx - 1 + Math.max(1, spotHits.length)) % Math.max(1, spotHits.length);
      spotResults.querySelectorAll(".spot-row").forEach((r, i) => r.classList.toggle("sel", i === spotIdx));
    } else if (e.key === "Enter") {
      e.preventDefault();
      spotHits[spotIdx]?.run();
      closeSpotlight();
    }
  });
  spotOverlay?.addEventListener("click", e => { if (e.target === spotOverlay) closeSpotlight(); });

  window.addEventListener("keydown", e => {
    if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === "k") {
      e.preventDefault();
      spotOverlay.classList.contains("open") ? closeSpotlight() : openSpotlight();
    } else if (e.key === "Escape") {
      closeSpotlight();
      closePopovers();
    }
  });

  /* ── Initialize Layout ── */
  layoutDefaultWindows();
})();
