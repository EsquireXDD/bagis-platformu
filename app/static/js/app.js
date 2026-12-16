/* =====================================================================
   Umut — Mikro etkileşimler (saf JavaScript, bağımlılık yok)
   ===================================================================== */
(() => {
  "use strict";

  const reduceMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  const finePointer = window.matchMedia("(hover: hover) and (pointer: fine)").matches;
  const $ = (s, el = document) => el.querySelector(s);
  const $$ = (s, el = document) => Array.from(el.querySelectorAll(s));

  /* -------- Navigasyon: scroll durumu + mobil menü + açılır menü -------- */
  const nav = $(".nav");
  if (nav) {
    const onScroll = () => nav.classList.toggle("is-scrolled", window.scrollY > 12);
    onScroll();
    window.addEventListener("scroll", onScroll, { passive: true });

    const toggle = $(".nav-toggle", nav);
    toggle?.addEventListener("click", () => {
      const links = $(".nav-links", nav);
      nav.style.setProperty("--links-h", `${links.offsetHeight}px`);
      const open = nav.classList.toggle("menu-open");
      toggle.setAttribute("aria-expanded", String(open));
      toggle.innerHTML = open ? '<i class="bi bi-x-lg"></i>' : '<i class="bi bi-list"></i>';
    });
  }

  $$(".dropdown").forEach((dd) => {
    const trigger = $(".dropdown-trigger", dd);
    trigger?.addEventListener("click", (e) => {
      e.stopPropagation();
      dd.classList.toggle("open");
      trigger.setAttribute("aria-expanded", String(dd.classList.contains("open")));
    });
  });
  document.addEventListener("click", (e) => {
    $$(".dropdown.open").forEach((dd) => { if (!dd.contains(e.target)) dd.classList.remove("open"); });
  });
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") $$(".dropdown.open").forEach((dd) => dd.classList.remove("open"));
  });

  /* -------- Tema (Karanlık/Aydınlık) & Yılbaşı/Klasik Mod -------- */
  const rootEl = document.documentElement;
  const themeBtn = $("[data-toggle-theme]");
  const themeLabel = $("[data-theme-label]");
  const themeIcon = $("[data-theme-icon]");
  const festiveInput = $("[data-toggle-festive]");
  const festiveLabel = $("[data-festive-label]");

  const syncThemeUI = () => {
    const isLight = rootEl.dataset.theme === "light";
    if (themeLabel) themeLabel.textContent = isLight ? "Aydınlık mod" : "Karanlık mod";
    if (themeIcon) themeIcon.className = isLight ? "bi bi-sun-fill" : "bi bi-moon-stars";
    const isFestive = rootEl.dataset.festive !== "off";
    if (festiveInput) festiveInput.checked = isFestive;
    if (festiveLabel) festiveLabel.textContent = isFestive ? "Açık (2027)" : "Kapalı (Klasik)";
  };
  syncThemeUI();

  themeBtn?.addEventListener("click", (e) => {
    e.stopPropagation();
    const next = rootEl.dataset.theme === "light" ? "dark" : "light";
    rootEl.dataset.theme = next;
    localStorage.setItem("umut_theme", next);
    syncThemeUI();
  });

  festiveInput?.addEventListener("change", () => {
    const next = festiveInput.checked ? "on" : "off";
    rootEl.dataset.festive = next;
    localStorage.setItem("umut_festive", next);
    syncThemeUI();
  });

  /* -------- Spotlight: imleci takip eden ışık -------- */
  if (finePointer) {
    document.addEventListener("pointermove", (e) => {
      const card = e.target.closest?.(".spotlight");
      if (!card) return;
      const r = card.getBoundingClientRect();
      card.style.setProperty("--mx", `${e.clientX - r.left}px`);
      card.style.setProperty("--my", `${e.clientY - r.top}px`);
    }, { passive: true });
  }

  /* -------- Manyetik butonlar -------- */
  if (finePointer && !reduceMotion) {
    $$(".magnetic").forEach((el) => {
      const strength = parseFloat(el.dataset.strength || "0.35");
      const label = $(".btn-label", el);
      let raf = null;
      el.addEventListener("pointermove", (e) => {
        const r = el.getBoundingClientRect();
        const x = e.clientX - (r.left + r.width / 2);
        const y = e.clientY - (r.top + r.height / 2);
        cancelAnimationFrame(raf);
        raf = requestAnimationFrame(() => {
          el.style.transform = `translate(${x * strength}px, ${y * strength}px)`;
          if (label) label.style.transform = `translate(${x * strength * 0.4}px, ${y * strength * 0.4}px)`;
        });
      });
      el.addEventListener("pointerleave", () => {
        cancelAnimationFrame(raf);
        el.style.transform = "";
        if (label) label.style.transform = "";
      });
    });
  }

  /* -------- Scroll ile giriş animasyonları + sayaçlar + ilerleme çubukları -------- */
  const formatNumber = (n, decimals = 0) =>
    n.toLocaleString("tr-TR", { minimumFractionDigits: decimals, maximumFractionDigits: decimals });

  const animateCount = (el) => {
    const target = parseFloat(el.dataset.count);
    const prefix = el.dataset.prefix || "";
    const suffix = el.dataset.suffix || "";
    const decimals = parseInt(el.dataset.decimals || "0", 10);
    if (reduceMotion || isNaN(target)) {
      el.textContent = prefix + formatNumber(target || 0, decimals) + suffix;
      return;
    }
    const duration = 1800;
    const start = performance.now();
    const tick = (now) => {
      const p = Math.min((now - start) / duration, 1);
      const eased = 1 - Math.pow(1 - p, 4);
      el.textContent = prefix + formatNumber(target * eased, decimals) + suffix;
      if (p < 1) requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  };

  const activate = (el) => {
    el.classList.add("is-visible");
    if (el.dataset.count !== undefined) animateCount(el);
    $$("[data-count]", el).forEach(animateCount);
    $$(".progress-bar[data-width]", el).forEach((b) => (b.style.width = `${b.dataset.width}%`));
    if (el.matches(".progress-bar[data-width]")) el.style.width = `${el.dataset.width}%`;
    $$(".ring-fg[data-offset]", el).forEach((c) => (c.style.strokeDashoffset = c.dataset.offset));
  };

  const observed = $$(".reveal, .reveal-scale, [data-animate]");
  if ("IntersectionObserver" in window) {
    const io = new IntersectionObserver((entries) => {
      entries.forEach((entry) => {
        if (entry.isIntersecting) {
          activate(entry.target);
          io.unobserve(entry.target);
        }
      });
    }, { threshold: 0.12, rootMargin: "0px 0px -40px 0px" });
    observed.forEach((el) => io.observe(el));
  } else {
    observed.forEach(activate);
  }

  /* -------- Toast bildirimleri -------- */
  $$(".toast").forEach((t, i) => {
    const close = () => { t.classList.add("hide"); setTimeout(() => t.remove(), 400); };
    $(".close", t)?.addEventListener("click", close);
    setTimeout(close, 5200 + i * 600);
  });

  /* -------- Sekmeler -------- */
  $$("[data-tabs]").forEach((root) => {
    const tabs = $$(".tab", root);
    const activateTab = (name) => {
      tabs.forEach((t) => t.classList.toggle("active", t.dataset.tab === name));
      $$(".tab-panel", root).forEach((p) => p.classList.toggle("active", p.id === name));
    };
    tabs.forEach((t) => t.addEventListener("click", () => {
      activateTab(t.dataset.tab);
      history.replaceState(null, "", `#${t.dataset.tab}`);
    }));
    const hash = location.hash.slice(1);
    if (hash && tabs.some((t) => t.dataset.tab === hash)) activateTab(hash);
  });

  /* -------- Tutar kutularında otomatik binlik nokta (5.000.000) -------- */
  const formatDots = (val) => {
    const digits = String(val || "").replace(/\D/g, "").replace(/^0+(?=\d)/, "");
    return digits.replace(/\B(?=(\d{3})+(?!\d))/g, ".");
  };
  $$("input[data-money]").forEach((inp) => {
    const apply = () => {
      const prevLen = inp.value.length;
      const pos = inp.selectionStart || 0;
      const formatted = formatDots(inp.value);
      inp.value = formatted;
      const delta = formatted.length - prevLen;
      if (document.activeElement === inp && inp.setSelectionRange) {
        const nextPos = Math.max(0, pos + delta);
        inp.setSelectionRange(nextPos, nextPos);
      }
    };
    inp.addEventListener("input", apply);
    if (inp.value) inp.value = formatDots(inp.value);
  });

  /* -------- Bağış tutarı çipleri -------- */
  const amountInput = $("#amount");
  if (amountInput) {
    const chips = $$(".amount-chip");
    const rawVal = () => amountInput.value.replace(/\D/g, "");
    const sync = () => chips.forEach((c) => c.classList.toggle("active", c.dataset.amount === rawVal()));
    chips.forEach((c) => c.addEventListener("click", () => {
      amountInput.value = formatDots(c.dataset.amount);
      sync();
      amountInput.dispatchEvent(new Event("input"));
    }));
    amountInput.addEventListener("input", sync);
    sync();
  }

  /* -------- Onay gerektiren formlar -------- */
  $$("form[data-confirm]").forEach((f) => {
    f.addEventListener("submit", (e) => { if (!confirm(f.dataset.confirm)) e.preventDefault(); });
  });

  /* -------- Anlık geri sayım (gün / saat / dakika / saniye) -------- */
  const pad = (n) => String(n).padStart(2, "0");
  const inlineTimers = $$("[data-countdown]");
  const gridTimers = $$("[data-countdown-grid]");
  if (inlineTimers.length || gridTimers.length) {
    const updateCountdowns = () => {
      const now = Date.now();
      inlineTimers.forEach((el) => {
        const target = new Date(el.dataset.countdown).getTime();
        const span = $("span", el) || el;
        if (isNaN(target)) return;
        const diff = Math.max(0, Math.floor((target - now) / 1000));
        if (diff === 0) { span.textContent = "Süre doldu"; return; }
        const d = Math.floor(diff / 86400);
        const h = Math.floor((diff % 86400) / 3600);
        const m = Math.floor((diff % 3600) / 60);
        const s = diff % 60;
        span.textContent = d > 0 ? `${d}g ${pad(h)}:${pad(m)}:${pad(s)}` : `${pad(h)}:${pad(m)}:${pad(s)}`;
      });
      gridTimers.forEach((el) => {
        const target = new Date(el.dataset.countdownGrid).getTime();
        if (isNaN(target)) return;
        const diff = Math.max(0, Math.floor((target - now) / 1000));
        const d = Math.floor(diff / 86400);
        const h = Math.floor((diff % 86400) / 3600);
        const m = Math.floor((diff % 3600) / 60);
        const s = diff % 60;
        const set = (cls, val) => { const node = $(cls, el); if (node) node.textContent = val; };
        set(".cd-d", pad(d));
        set(".cd-h", pad(h));
        set(".cd-m", pad(m));
        set(".cd-s", pad(s));
      });
    };
    updateCountdowns();
    setInterval(updateCountdowns, 1000);
  }

  /* -------- Canlı Destekçiler listesi (5 sn'de bir anlık güncellenir) -------- */
  const liveDonors = $("[data-live-donors]");
  if (liveDonors) {
    const endpoint = liveDonors.dataset.liveDonors;
    const listEl = $("[data-donors-list]", liveDonors);
    const countEl = $("[data-donors-count]", liveDonors);
    const esc = (s) => String(s || "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
    const fmtTL = (n) => "₺" + Number(n || 0).toLocaleString("tr-TR", { maximumFractionDigits: 2 });
    const fmtTime = (iso) => {
      if (!iso) return "";
      const d = new Date(iso);
      return isNaN(d) ? "" : d.toLocaleDateString("tr-TR", { day: "numeric", month: "long", year: "numeric", hour: "2-digit", minute: "2-digit" });
    };
    let lastHash = "";

    const refreshDonors = async () => {
      if (document.hidden) return;
      try {
        const res = await fetch(endpoint, { headers: { Accept: "application/json" } });
        if (!res.ok) return;
        const data = await res.json();
        const sig = JSON.stringify(data.results.map((x) => [x.id, x.amount, x.avatar_url]));
        if (sig === lastHash) return;
        lastHash = sig;
        if (countEl) countEl.textContent = data.count;
        if (!data.results.length) {
          listEl.innerHTML = '<p class="small muted text-center" style="padding:18px 0">Bu kampanyanın ilk destekçisi sen olabilirsin.</p>';
          return;
        }
        listEl.innerHTML = data.results.map((d) => {
          const initial = d.donor === "Anonim Bağışçı" ? "?" : esc(d.donor.charAt(0));
          const avatarInner = d.avatar_url ? `<img src="${esc(d.avatar_url)}" alt="${esc(d.donor)}" loading="lazy">` : initial;
          const amt = Number(d.amount);
          const tier = amt >= 1000000 ? " avatar-mythic" : amt > 100000 ? " avatar-legend" : amt > 10000 ? " avatar-ice" : amt > 1000 ? " avatar-fire" : "";
          const msg = d.message ? `<div class="xs muted" style="white-space:normal">“${esc(d.message)}”</div>` : "";
          return `<div class="feed-item">
            <span class="avatar${tier}">${avatarInner}</span>
            <div class="grow">
              <div class="t" style="font-weight:500">${esc(d.donor)}</div>
              ${msg}
              <div class="xs dim">${fmtTime(d.created_at)}</div>
            </div>
            <span class="feed-amount tabular">${fmtTL(d.amount)}</span>
          </div>`;
        }).join("");
      } catch (_) {}
    };
    setInterval(refreshDonors, 5000);
  }

  /* -------- Hero: etkileşimli "bağ ağı" tuvali --------
     Her nokta bir insanı temsil eder; imleç yaklaştıkça aralarındaki bağlar güçlenir. */
  const canvas = $(".hero-canvas");
  if (canvas && !reduceMotion) {
    const ctx = canvas.getContext("2d");
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    const mouse = { x: -9999, y: -9999, tx: -9999, ty: -9999 };
    let w = 0, h = 0, points = [], running = true;

    const resize = () => {
      const r = canvas.getBoundingClientRect();
      w = r.width; h = r.height;
      canvas.width = w * dpr; canvas.height = h * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const count = Math.round(Math.min(110, (w * h) / 14000));
      points = Array.from({ length: count }, () => ({
        x: Math.random() * w,
        y: Math.random() * h,
        vx: (Math.random() - 0.5) * 0.22,
        vy: (Math.random() - 0.5) * 0.22,
        r: Math.random() * 1.4 + 0.5,
        a: Math.random() < 0.12, // vurgulu noktalar
      }));
    };

    const step = () => {
      if (!running) return;
      mouse.x += (mouse.tx - mouse.x) * 0.08;
      mouse.y += (mouse.ty - mouse.y) * 0.08;
      ctx.clearRect(0, 0, w, h);

      for (const p of points) {
        p.x += p.vx; p.y += p.vy;
        if (p.x < -20) p.x = w + 20; if (p.x > w + 20) p.x = -20;
        if (p.y < -20) p.y = h + 20; if (p.y > h + 20) p.y = -20;
        const dx = p.x - mouse.x, dy = p.y - mouse.y;
        const d = Math.hypot(dx, dy);
        if (d < 160 && d > 0) { p.x += (dx / d) * 0.6; p.y += (dy / d) * 0.6; }
      }

      const isLight = rootEl.dataset.theme === "light";
      for (let i = 0; i < points.length; i++) {
        const a = points[i];
        for (let j = i + 1; j < points.length; j++) {
          const b = points[j];
          const dx = a.x - b.x, dy = a.y - b.y;
          const dist = dx * dx + dy * dy;
          if (dist < 15000) {
            const mx = (a.x + b.x) / 2 - mouse.x, my = (a.y + b.y) / 2 - mouse.y;
            const near = Math.max(0, 1 - Math.hypot(mx, my) / 260);
            const alpha = (1 - dist / 15000) * ((isLight ? 0.14 : 0.07) + near * 0.5);
            ctx.strokeStyle = near > 0.05
              ? (isLight ? `rgba(22,163,74,${alpha})` : `rgba(74,222,128,${alpha})`)
              : (isLight ? `rgba(15,23,42,${alpha})` : `rgba(255,255,255,${alpha})`);
            ctx.lineWidth = 0.6 + near * 0.6;
            ctx.beginPath(); ctx.moveTo(a.x, a.y); ctx.lineTo(b.x, b.y); ctx.stroke();
          }
        }
      }
      for (const p of points) {
        ctx.beginPath();
        ctx.arc(p.x, p.y, p.a ? p.r + 0.8 : p.r, 0, Math.PI * 2);
        ctx.fillStyle = p.a
          ? (isLight ? "rgba(22,163,74,0.85)" : "rgba(34,197,94,0.9)")
          : (isLight ? "rgba(15,23,42,0.32)" : "rgba(237,237,237,0.45)");
        ctx.fill();
      }
      requestAnimationFrame(step);
    };

    const hero = canvas.parentElement;
    hero.addEventListener("pointermove", (e) => {
      const r = canvas.getBoundingClientRect();
      mouse.tx = e.clientX - r.left; mouse.ty = e.clientY - r.top;
    }, { passive: true });
    hero.addEventListener("pointerleave", () => { mouse.tx = -9999; mouse.ty = -9999; });

    // Görünmezken çizimi durdur (performans)
    new IntersectionObserver(([entry]) => {
      const was = running;
      running = entry.isIntersecting;
      if (running && !was) requestAnimationFrame(step);
    }).observe(canvas);

    window.addEventListener("resize", resize);
    resize();
    requestAnimationFrame(step);
  }

  /* -------- Hero paralaks (orb hafifçe imleci takip eder) -------- */
  const orb = $(".hero .hero-orb");
  if (orb && finePointer && !reduceMotion) {
    window.addEventListener("pointermove", (e) => {
      const x = (e.clientX / window.innerWidth - 0.5) * 30;
      const y = (e.clientY / window.innerHeight - 0.5) * 30;
      orb.style.translate = `${x}px ${y}px`;
    }, { passive: true });
  }

  /* -------- Site geneli yılbaşı kar tanesi efekti -------- */
  const snow = $(".snow-canvas");
  if (snow && !reduceMotion) {
    const sctx = snow.getContext("2d");
    const dpr = Math.min(window.devicePixelRatio || 1, 2);
    let sw = 0, sh = 0, flakes = [], wind = 0, targetWind = 0;

    const resetFlake = (f, randomY = false) => {
      const depth = Math.random();
      f.x = Math.random() * sw;
      f.y = randomY ? Math.random() * sh : -10 - Math.random() * 40;
      f.r = 1 + depth * 2.6;
      f.vy = 0.45 + depth * 1.15;
      f.sway = 0.3 + Math.random() * 0.7;
      f.phase = Math.random() * Math.PI * 2;
      f.alpha = 0.25 + depth * 0.6;
      f.crystal = depth > 0.72; // Büyük taneler 6 köşeli kristal kar tanesi
      f.rot = Math.random() * Math.PI;
      f.vrot = (Math.random() - 0.5) * 0.015;
      return f;
    };

    const resizeSnow = () => {
      sw = window.innerWidth;
      sh = window.innerHeight;
      snow.width = sw * dpr;
      snow.height = sh * dpr;
      sctx.setTransform(dpr, 0, 0, dpr, 0, 0);
      const count = Math.round(Math.min(110, Math.max(45, (sw * sh) / 16000)));
      flakes = Array.from({ length: count }, () => resetFlake({}, true));
    };

    if (finePointer) {
      window.addEventListener("pointermove", (e) => {
        targetWind = (e.clientX / (sw || 1) - 0.5) * 0.9;
      }, { passive: true });
    }

    let t = 0;
    const drawSnow = () => {
      if (!document.hidden && rootEl.dataset.festive !== "off") {
        const isLight = rootEl.dataset.theme === "light";
        const snowRGB = isLight ? "100, 145, 185" : "235, 248, 255";
        t += 0.012;
        wind += (targetWind - wind) * 0.03;
        sctx.clearRect(0, 0, sw, sh);
        for (const f of flakes) {
          f.y += f.vy;
          f.x += Math.sin(t + f.phase) * f.sway + wind * (f.r * 0.35);
          if (f.y > sh + 10) resetFlake(f, false);
          if (f.x < -10) f.x = sw + 10;
          if (f.x > sw + 10) f.x = -10;

          if (f.crystal) {
            f.rot += f.vrot;
            sctx.save();
            sctx.translate(f.x, f.y);
            sctx.rotate(f.rot);
            sctx.strokeStyle = `rgba(${snowRGB}, ${f.alpha})`;
            sctx.lineWidth = 0.9;
            const arm = f.r * 1.9;
            for (let k = 0; k < 3; k++) {
              sctx.beginPath();
              sctx.moveTo(-arm, 0);
              sctx.lineTo(arm, 0);
              sctx.stroke();
              sctx.rotate(Math.PI / 3);
            }
            sctx.restore();
          } else {
            sctx.beginPath();
            sctx.arc(f.x, f.y, f.r, 0, Math.PI * 2);
            sctx.fillStyle = `rgba(${snowRGB}, ${f.alpha})`;
            sctx.fill();
          }
        }
      }
      requestAnimationFrame(drawSnow);
    };

    window.addEventListener("resize", resizeSnow);
    resizeSnow();
    requestAnimationFrame(drawSnow);
  }

  /* -------- >100.000 ₺ Efsanevi Bağış Site Geneli Kutlama Sahnesi -------- */
  (() => {
    const STORAGE_KEY = "umut_seen_legends";
    const esc = (s) => String(s || "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
    const getSeen = () => { try { return JSON.parse(localStorage.getItem(STORAGE_KEY) || "[]"); } catch { return []; } };
    const markSeen = (id) => {
      const s = getSeen();
      if (!s.includes(id)) { s.push(id); localStorage.setItem(STORAGE_KEY, JSON.stringify(s.slice(-30))); }
    };

    let showing = false;

    const launchCelebration = (item) => {
      if (showing) return;
      showing = true;
      markSeen(item.id);

      const targetAmt = Number(item.amount || 0);
      const isMythic = targetAmt >= 1000000;
      const avatarCls = isMythic ? "avatar-mythic" : "avatar-legend";

      const overlay = document.createElement("div");
      overlay.className = "legend-overlay" + (isMythic ? " is-mythic" : "");
      overlay.innerHTML = `
        <canvas class="legend-canvas" aria-hidden="true"></canvas>
        <div class="legend-rays" aria-hidden="true"></div>
        ${isMythic ? '<div class="legend-rays-2" aria-hidden="true"></div>' : ""}
        <div class="legend-card${isMythic ? " is-mythic" : ""}" role="dialog" aria-modal="true" aria-label="Efsanevi bağış kutlaması">
          <div class="legend-avatar-wrap">
            <span class="legend-shockwave"></span>
            <span class="legend-shockwave"></span>
            ${isMythic ? '<span class="legend-shockwave"></span>' : ""}
            <span class="avatar ${avatarCls} legend-avatar">${item.avatar_url ? `<img src="${esc(item.avatar_url)}" alt="${esc(item.donor)}">` : esc(item.initial)}</span>
          </div>
          <span class="legend-eyebrow">${isMythic ? "✦ Milyoner Destek · Tarihi Bağış ✦" : "✦ Efsanevi Destek ✦"}</span>
          <div class="legend-name">${esc(item.donor)}</div>
          <div class="legend-amount tabular">₺0</div>
          <p class="small muted"><b>${esc(item.campaign_title)}</b> kampanyasına ${isMythic ? "tarihe geçecek dev bir destek verdi!" : "dev bir destek verdi!"}</p>
          ${item.message ? `<p class="small mt-2" style="color:${isMythic ? "#E9D5FF" : "#FEF08A"}">“${esc(item.message)}”</p>` : ""}
          <div class="flex gap-2 wrap mt-4" style="justify-content:center">
            <a href="/kampanyalar/${item.campaign_id}" class="btn btn-primary btn-sm">Kampanyayı Gör <i class="bi bi-arrow-right"></i></a>
            <button type="button" class="btn btn-sm" data-legend-close>${isMythic ? "İnanılmaz!" : "Harika!"}</button>
          </div>
          <div class="legend-timer"><span></span></div>
        </div>
      `;
      document.body.appendChild(overlay);
      requestAnimationFrame(() => overlay.classList.add("show"));

      // Tutar sayacı animasyonu
      const amtEl = $(".legend-amount", overlay);
      const startT = performance.now();
      const dur = isMythic ? 2000 : 1400;
      const tickAmt = (now) => {
        const p = Math.min((now - startT) / dur, 1);
        const eased = 1 - Math.pow(1 - p, 4);
        amtEl.textContent = "₺" + Math.round(targetAmt * eased).toLocaleString("tr-TR");
        if (p < 1) requestAnimationFrame(tickAmt);
      };
      requestAnimationFrame(tickAmt);

      // Parçacık & havai fişek tuvali
      const cvs = $(".legend-canvas", overlay);
      const ctx = cvs.getContext("2d");
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      let cw = window.innerWidth, ch = window.innerHeight, alive = true;
      cvs.width = cw * dpr; cvs.height = ch * dpr;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);

      const palette = isMythic
        ? ["#FFFFFF", "#67E8F9", "#C084FC", "#F472B6", "#FEF08A", "#4ADE80", "#38BDF8"]
        : ["#FEF08A", "#FACC15", "#F59E0B", "#34D399", "#FFFFFF", "#86EFAC"];
      const particles = [];
      const rockets = [];
      const stars = isMythic
        ? Array.from({ length: 70 }, () => ({
            x: Math.random() * cw, y: Math.random() * ch,
            r: 0.7 + Math.random() * 1.6, phase: Math.random() * Math.PI * 2,
          }))
        : [];

      const burst = (cx, cy, count, power = 8.5) => {
        for (let i = 0; i < count; i++) {
          const angle = (Math.PI * 2 * i) / count + (Math.random() - 0.5) * 0.35;
          const speed = 2.2 + Math.random() * power;
          particles.push({
            x: cx, y: cy, px: cx, py: cy,
            vx: Math.cos(angle) * speed,
            vy: Math.sin(angle) * speed - (isMythic ? 1.4 : 2.2),
            size: 2.2 + Math.random() * (isMythic ? 5.2 : 4.2),
            rot: Math.random() * Math.PI * 2,
            vrot: (Math.random() - 0.5) * 0.25,
            color: palette[Math.floor(Math.random() * palette.length)],
            life: 1,
            decay: isMythic ? (0.006 + Math.random() * 0.008) : (0.008 + Math.random() * 0.009),
            shape: isMythic ? (Math.random() < 0.35 ? "diamond" : Math.random() < 0.6 ? "spark" : "rect") : (Math.random() < 0.45 ? "rect" : "star"),
          });
        }
      };

      const launchRocket = (tx, ty) => {
        if (!alive) return;
        rockets.push({
          x: tx + (Math.random() - 0.5) * 80, y: ch + 20,
          tx, ty,
          color: palette[Math.floor(Math.random() * palette.length)],
        });
      };

      if (isMythic) {
        burst(cw * 0.5, ch * 0.45, 140, 11);
        [
          [200, 0.2, 0.28], [600, 0.8, 0.28], [1100, 0.35, 0.22],
          [1650, 0.68, 0.24], [2400, 0.18, 0.42], [3000, 0.82, 0.4],
          [3900, 0.5, 0.25], [4800, 0.28, 0.32], [5600, 0.72, 0.32],
        ].forEach(([delay, rx, ry]) => setTimeout(() => launchRocket(cw * rx, ch * ry), delay));
      } else {
        burst(cw * 0.5, ch * 0.45, 95);
        setTimeout(() => alive && burst(cw * 0.25, ch * 0.35, 55), 450);
        setTimeout(() => alive && burst(cw * 0.75, ch * 0.35, 55), 850);
      }

      let frame = 0;
      const drawBurst = () => {
        if (!alive) return;
        frame++;
        ctx.clearRect(0, 0, cw, ch);

        if (isMythic) {
          for (const st of stars) {
            const a = 0.25 + 0.65 * Math.abs(Math.sin(frame * 0.03 + st.phase));
            ctx.beginPath();
            ctx.arc(st.x, st.y, st.r, 0, Math.PI * 2);
            ctx.fillStyle = `rgba(255,255,255,${a})`;
            ctx.fill();
          }
          for (let i = rockets.length - 1; i >= 0; i--) {
            const rk = rockets[i];
            rk.x += (rk.tx - rk.x) * 0.09;
            rk.y += (rk.ty - rk.y) * 0.09 - 4;
            ctx.beginPath();
            ctx.arc(rk.x, rk.y, 3, 0, Math.PI * 2);
            ctx.fillStyle = rk.color;
            ctx.shadowColor = rk.color;
            ctx.shadowBlur = 14;
            ctx.fill();
            ctx.shadowBlur = 0;
            if (rk.y <= rk.ty + 18) {
              burst(rk.x, rk.y, 85, 9.5);
              rockets.splice(i, 1);
            }
          }
        }

        for (let i = particles.length - 1; i >= 0; i--) {
          const p = particles[i];
          p.px = p.x; p.py = p.y;
          p.x += p.vx; p.y += p.vy;
          p.vy += isMythic ? 0.09 : 0.11;
          p.vx *= 0.988;
          p.rot += p.vrot; p.life -= p.decay;
          if (p.life <= 0) { particles.splice(i, 1); continue; }
          ctx.save();
          ctx.globalAlpha = p.life;
          ctx.fillStyle = p.color;
          ctx.strokeStyle = p.color;
          if (p.shape === "spark") {
            ctx.lineWidth = 2;
            ctx.beginPath(); ctx.moveTo(p.px, p.py); ctx.lineTo(p.x, p.y); ctx.stroke();
          } else if (p.shape === "diamond") {
            ctx.translate(p.x, p.y); ctx.rotate(p.rot);
            ctx.beginPath();
            ctx.moveTo(0, -p.size); ctx.lineTo(p.size * 0.7, 0);
            ctx.lineTo(0, p.size); ctx.lineTo(-p.size * 0.7, 0);
            ctx.closePath(); ctx.fill();
          } else if (p.shape === "rect") {
            ctx.translate(p.x, p.y); ctx.rotate(p.rot);
            ctx.fillRect(-p.size, -p.size * 0.45, p.size * 2, p.size * 0.9);
          } else {
            ctx.beginPath(); ctx.arc(p.x, p.y, p.size * 0.6, 0, Math.PI * 2); ctx.fill();
          }
          ctx.restore();
        }
        if (particles.length || rockets.length || isMythic) requestAnimationFrame(drawBurst);
      };
      requestAnimationFrame(drawBurst);

      const close = () => {
        if (!alive) return;
        alive = false;
        overlay.classList.remove("show");
        setTimeout(() => { overlay.remove(); showing = false; }, 500);
      };

      $("[data-legend-close]", overlay).addEventListener("click", close);
      overlay.addEventListener("click", (e) => { if (e.target === overlay) close(); });
      $(".legend-timer span", overlay).addEventListener("animationend", close);
    };

    const checkLegendary = async () => {
      if (showing || document.hidden) return;
      try {
        const res = await fetch("/api/legendary-donations", { headers: { Accept: "application/json" } });
        if (!res.ok) return;
        const data = await res.json();
        const seen = getSeen();
        const next = (data.results || []).find((d) => !seen.includes(d.id));
        if (next) launchCelebration(next);
      } catch (_) {}
    };

    setTimeout(checkLegendary, 700);
    setInterval(checkLegendary, 6000);
  })();
})();
