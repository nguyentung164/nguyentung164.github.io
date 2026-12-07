(function () {
  const root = document.documentElement;
  const saved = localStorage.getItem("theme");
  const prefersLight = window.matchMedia && window.matchMedia("(prefers-color-scheme: light)").matches;
  const initial = saved || (prefersLight ? "light" : "dark");
  root.setAttribute("data-theme", initial);

  document.addEventListener("DOMContentLoaded", () => {
    // Theme toggle
    const toggle = document.getElementById("theme-toggle");
    if (toggle) {
      toggle.addEventListener("click", () => {
        const next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
        root.setAttribute("data-theme", next);
        localStorage.setItem("theme", next);
      });
    }

    // Project category filter
    const projButtons = document.querySelectorAll("[data-project-filter]");
    const projRows = document.querySelectorAll(".project-row");
    projButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        const cat = btn.getAttribute("data-project-filter");
        projButtons.forEach((b) => b.classList.toggle("active", b === btn));
        projRows.forEach((row) => {
          const cats = (row.getAttribute("data-categories") || "").split(",");
          const match = cat === "all" || cats.includes(cat);
          row.classList.toggle("is-hidden", !match);
        });
      });
    });

    // Notes tag + keyword filter
    const noteButtons = document.querySelectorAll("[data-note-tag]");
    const noteRows = document.querySelectorAll(".note-row");
    const searchInput = document.getElementById("note-search");
    const emptyEl = document.getElementById("notes-empty");
    let activeTag = "all";

    function filterNotes() {
      const q = (searchInput ? searchInput.value : "").trim().toLowerCase();
      let visible = 0;
      noteRows.forEach((row) => {
        const tags = (row.getAttribute("data-tags") || "").split(",");
        const hay = (row.getAttribute("data-search") || "").toLowerCase();
        const okTag = activeTag === "all" || tags.includes(activeTag);
        const okQuery = !q || hay.includes(q);
        const show = okTag && okQuery;
        row.classList.toggle("is-hidden", !show);
        if (show) visible += 1;
      });
      if (emptyEl) emptyEl.style.display = visible === 0 ? "block" : "none";
    }

    noteButtons.forEach((btn) => {
      btn.addEventListener("click", () => {
        activeTag = btn.getAttribute("data-note-tag") || "all";
        noteButtons.forEach((b) => b.classList.toggle("active", b === btn));
        filterNotes();
      });
    });

    if (searchInput) {
      searchInput.addEventListener("input", filterNotes);
      document.addEventListener("keydown", (e) => {
        if (e.key === "/" && document.activeElement !== searchInput && !e.metaKey && !e.ctrlKey && !e.altKey) {
          const tag = (document.activeElement && document.activeElement.tagName) || "";
          if (tag !== "INPUT" && tag !== "TEXTAREA") {
            e.preventDefault();
            searchInput.focus();
          }
        }
      });
    }

    // Copy buttons for code blocks
    document.querySelectorAll(".copy-btn").forEach((btn) => {
      btn.addEventListener("click", async () => {
        const code = btn.closest(".code-block")?.querySelector("pre code")?.textContent || "";
        try {
          await navigator.clipboard.writeText(code);
          const orig = btn.textContent;
          btn.textContent = "COPIED";
          setTimeout(() => { btn.textContent = orig; }, 1400);
        } catch {
          btn.textContent = "ERR";
        }
      });
    });

    // Subtle scroll reveal
    const reveals = document.querySelectorAll(".reveal");
    if ("IntersectionObserver" in window) {
      const io = new IntersectionObserver((entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            entry.target.classList.add("in-view");
            io.unobserve(entry.target);
          }
        });
      }, { threshold: 0.08 });
      reveals.forEach((el) => io.observe(el));
    } else {
      reveals.forEach((el) => el.classList.add("in-view"));
    }
  });
})();
