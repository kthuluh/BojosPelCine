/* Bojos Pel Cine — lògica de la web (sense framework, sense build).
   Dades: data/podcasts.json, data/videos.json, data/news.json
   Config: js/config.js · Idiomes: js/i18n.js */
(function () {
  "use strict";
  const CFG = window.BPC_CONFIG || {};
  const I18N = window.BPC_I18N || {};
  const $ = (s, c) => (c || document).querySelector(s);
  const $$ = (s, c) => Array.from((c || document).querySelectorAll(s));
  const esc = (s) => String(s ?? "").replace(/[&<>"']/g, (m) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[m]));
  const fmt = (d, lang) => { try { return new Intl.DateTimeFormat(lang === "ca" ? "ca-ES" : lang === "es" ? "es-ES" : "en-GB", { day: "numeric", month: "long", year: "numeric" }).format(new Date(d + "T12:00:00")); } catch { return d; } };
  const loc = (v, lang) => (v && typeof v === "object") ? (v[lang] || v.ca || v.es || v.en || "") : (v || "");

  let lang = localStorage.getItem("bpc_lang") || "ca";
  if (!I18N[lang]) lang = "ca";
  const t = (key, vars) => {
    let s = (I18N[lang] && I18N[lang][key]) || (I18N.ca && I18N.ca[key]) || key;
    if (vars) for (const k in vars) s = s.replace("{" + k + "}", vars[k]);
    return s;
  };
  const locale = () => lang === "ca" ? "ca-ES" : lang === "es" ? "es-ES" : "en-GB";

  /* ---------- Idioma ---------- */
  function applyLang(l, save) {
    lang = l;
    document.documentElement.lang = l;
    $$("[data-i18n]").forEach((el) => { el.textContent = t(el.dataset.i18n); });
    $$("[data-i18n-ph]").forEach((el) => { el.placeholder = t(el.dataset.i18nPh); });
    $$(".lang__btn").forEach((b) => b.setAttribute("aria-pressed", String(b.dataset.lang === l)));
    if (save !== false) localStorage.setItem("bpc_lang", l);
    $("#heroPodcastBtn").textContent = "♪  " + t("hero.listen");
    $("#heroVideoBtn").textContent = "▶  " + t("hero.watch");
    $("#podcastAllIvoox").textContent = t("podcast.allIvoox");
    $("#videosChannelBtn").textContent = t("videos.channel");
    $("#appPlayBtn").textContent = "▣  " + t("app.play");
    $("#marqueeTrack").textContent = (t("marquee") || "").repeat(4);
    $("#contactEmailLink").textContent = CFG.contactEmail || "";
    $("#contactEmailLink").href = "mailto:" + (CFG.contactEmail || "");
    $("#year").textContent = new Date().getFullYear();
    renderAll();
  }
  $$(".lang__btn").forEach((b) => b.addEventListener("click", () => applyLang(b.dataset.lang)));

  /* ---------- Socials ---------- */
  const ICONS = {
    instagram: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="3" width="18" height="18" rx="5"/><circle cx="12" cy="12" r="4"/><circle cx="17.2" cy="6.8" r="1" fill="currentColor" stroke="none"/></svg>',
    youtube: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M23 7.2s-.2-1.6-.9-2.3c-.9-.9-1.9-.9-2.4-1C16.6 3.6 12 3.6 12 3.6s-4.6 0-7.7.3c-.5.1-1.5.1-2.4 1C1.2 5.6 1 7.2 1 7.2S.8 9.1.8 11v1.8c0 1.9.2 3.8.2 3.8s.2 1.6.9 2.3c.9.9 2 .9 2.6 1 1.9.2 7.5.3 7.5.3s4.6 0 7.7-.3c.5-.1 1.5-.1 2.4-1 .7-.7.9-2.3.9-2.3s.2-1.9.2-3.8V11c0-1.9-.2-3.8-.2-3.8zM9.7 15.1V8.4l6.1 3.4-6.1 3.3z"/></svg>',
    facebook: '<svg viewBox="0 0 24 24" fill="currentColor"><path d="M13.5 21v-8h2.7l.4-3.2h-3.1V7.7c0-.9.3-1.6 1.6-1.6H17V3.2c-.3 0-1.3-.1-2.5-.1-2.5 0-4.2 1.5-4.2 4.3v2.4H7.8V13h2.5v8h3.2z"/></svg>',
    spotify: '<svg viewBox="0 0 24 24" fill="currentColor"><circle cx="12" cy="12" r="11"/><path d="M7.2 10.2c3.4-1 7.3-.5 9.7 1.3M7.5 13c3-1 6.3-.6 8.4 1M8 15.7c2.4-.8 4.9-.4 6.6.9" stroke="#04120f" stroke-width="1.6" fill="none" stroke-linecap="round"/></svg>',
    ivoox: '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="9"/><circle cx="12" cy="12" r="3" fill="currentColor" stroke="none"/></svg>',
  };
  function socialLinks(el) {
    if (!el || !CFG.socials) return;
    el.innerHTML = Object.entries(CFG.socials).map(([k, url]) =>
      `<a class="social" href="${esc(url)}" target="_blank" rel="noopener" aria-label="${esc(t("social." + k))}">${ICONS[k] || ""}<span>${esc(t("social." + k))}</span></a>`).join("");
  }

  /* ---------- Dades ---------- */
  const state = { podcasts: [], videos: [], news: [], podcastPlatform: "all", videoCat: "all", podcastQuery: "", videoQuery: "" };
  const loadJSON = (p) => fetch(p).then((r) => { if (!r.ok) throw new Error(p); return r.json(); }).catch(() => null);

  function locDate(d) { return d ? fmt(d, lang) : ""; }

  /* ---------- Podcast ---------- */
  function renderPodcasts() {
    const grid = $("#podcastGrid"); if (!grid) return;
    const list = state.podcasts.filter((e) => {
      if (state.podcastPlatform === "ivoox" && e.platform === "spotify") return false;
      if (state.podcastPlatform === "spotify" && e.platform === "ivoox") return false;
      const q = state.podcastQuery.toLowerCase();
      return !q || [loc(e.title), loc(e.description)].join(" ").toLowerCase().includes(q);
    });
    grid.innerHTML = list.map((e, i) => `
      <article class="pcard reveal in">
        <div class="pcard__meta"><span class="tag">${esc(e.platform === "both" ? "Spotify · iVoox" : e.platform === "ivoox" ? "iVoox" : "Spotify")}</span>
        <span>${esc(locDate(e.date))}</span>${e.duration_min ? `<span>· ${t("podcast.min", { n: e.duration_min })}</span>` : ""}</div>
        <h3>${esc(loc(e.title))}</h3>
        <p>${esc(loc(e.description))}</p>
        ${e.audio_url ? `<audio controls preload="none" src="${esc(e.audio_url)}"></audio>` : ""}
        <div class="pcard__actions">
          ${e.ivoox_url ? `<a class="primary" href="${esc(e.ivoox_url)}" target="_blank" rel="noopener">♪ ${esc(t("podcast.listenIvoox"))}</a>` : ""}
          ${e.spotify_url ? `<a href="${esc(e.spotify_url)}" target="_blank" rel="noopener">▶ ${esc(t("podcast.listenSpotify"))}</a>` : ""}
        </div>
      </article>`).join("");
    $("#podcastEmpty").hidden = list.length > 0;
    const latest = state.podcasts[0];
    $("#podcastUpdated").textContent = latest ? t("podcast.updated", { date: locDate(latest.date), n: state.podcasts.length }) : "";
  }

  /* ---------- Vídeos ---------- */
  function openVideo(id, title) {
    $("#modalPlayer").innerHTML = `<iframe src="https://www.youtube-nocookie.com/embed/${encodeURIComponent(id)}?autoplay=1&rel=0" title="${esc(title)}" allow="accelerometer; autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen></iframe>`;
    $("#modalTitle").textContent = title;
    $("#videoModal").hidden = false;
    document.body.style.overflow = "hidden";
  }
  function closeVideo() {
    $("#videoModal").hidden = true;
    $("#modalPlayer").innerHTML = "";
    document.body.style.overflow = "";
  }
  function renderVideos() {
    const grid = $("#videoGrid"); if (!grid) return;
    const list = state.videos.filter((v) => {
      if (state.videoCat !== "all" && v.category !== state.videoCat) return false;
      const q = state.videoQuery.toLowerCase();
      return !q || loc(v.title).toLowerCase().includes(q);
    });
    const featured = state.videos[0];
    $("#featuredVideo").innerHTML = featured ? `
      <button class="featured__thumb" data-video="${esc(featured.id)}" aria-label="${esc(t("common.watch"))}: ${esc(loc(featured.title))}">
        <img src="https://i.ytimg.com/vi/${esc(featured.id)}/hqdefault.jpg" alt="${esc(loc(featured.title))}" loading="lazy">
        <span class="featured__play"><span>▶</span></span>
      </button>
      <div class="featured__body">
        <span class="tag">${esc(t("videos.latest"))} · ${esc(locDate(featured.date))}</span>
        <h3>${esc(loc(featured.title))}</h3><p>${esc(loc(featured.description))}</p>
        <div><button class="btn btn--primary" data-video="${esc(featured.id)}">▶ ${esc(t("common.watch"))}</button></div>
      </div>` : "";
    grid.innerHTML = list.slice(featured ? 1 : 0).map((v) => `
      <button class="vcard" data-video="${esc(v.id)}">
        <span class="vcard__thumb"><img src="https://i.ytimg.com/vi/${esc(v.id)}/hqdefault.jpg" alt="${esc(loc(v.title))}" loading="lazy"></span>
        <h3>${esc(loc(v.title))}</h3><p>${esc(locDate(v.date))}</p>
      </button>`).join("");
    $("#videoEmpty").hidden = list.length > 0;
    $("#videosUpdated").textContent = featured ? t("videos.updated", { date: locDate(featured.date), n: state.videos.length }) : "";
    $$("[data-video]", document).forEach((b) => b.addEventListener("click", () => {
      const v = state.videos.find((x) => x.id === b.dataset.video);
      if (v) openVideo(v.id, loc(v.title));
    }));
  }

  /* ---------- Novetats ---------- */
  function renderNews() {
    const grid = $("#newsGrid"); if (!grid) return;
    const today = new Date().toISOString().slice(0, 10);
    const items = [];
    (state.news.auto || []).forEach((n) => items.push({ ...n, auto: true }));
    // Les novetats manuals caduquen: si tenen «expires» i ja ha passat, no es mostren.
    (state.news.manual || []).filter((n) => !n.expires || n.expires >= today).forEach((n) => items.push({ ...n, auto: false }));
    items.sort((a, b) => (b.date || "").localeCompare(a.date || ""));
    if (!items.length) { grid.innerHTML = `<p class="empty">${esc(t("news.empty"))}</p>`; return; }
    grid.innerHTML = items.slice(0, 6).map((n) => `
      <article class="ncard">
        <div class="pcard__meta"><span class="tag">${esc(n.auto ? t("news.auto") : t("news.manual"))}</span><span>${esc(locDate(n.date))}</span>${n.tag ? `<span>${esc(loc(n.tag))}</span>` : ""}</div>
        <h3>${esc(loc(n.title))}</h3><p>${esc(loc(n.description))}</p>
        ${n.url ? `<div class="ncard__foot"><a href="${esc(n.url)}" target="_blank" rel="noopener">${esc(loc(n.url_label) || t("news.readMore"))} →</a></div>` : ""}
      </article>`).join("");
  }

  function renderAll() { renderPodcasts(); renderVideos(); renderNews(); }

  async function initData() {
    const [p, v, n] = await Promise.all([loadJSON("data/podcasts.json"), loadJSON("data/videos.json"), loadJSON("data/news.json")]);
    state.podcasts = (p && p.episodes) || [];
    state.videos = (v && v.videos) || [];
    state.news = n || { manual: [], auto: [] };
    // Novetats automàtiques en directe: si data/news.json no les porta,
    // es deriven del darrer episodi i del darrer vídeo (mai trenca).
    if (!state.news.auto || !state.news.auto.length) {
      // Mateixa lògica que scripts/sync_content.py: finestra de 90 dies,
      // fins a 4 de cada font; si en queden menys de 2, els 2 més recents.
      const cutoff = new Date(Date.now() - 90 * 864e5).toISOString().slice(0, 10);
      const recent = (arr, n) => { const fresh = arr.filter((x) => (x.date || "") >= cutoff); return fresh.length >= 2 ? fresh.slice(0, n) : arr.slice(0, 2); };
      const auto = [];
      recent(state.podcasts, 4).forEach((ep) => auto.push({ id: "auto-podcast-" + ep.id, date: ep.date, tag: { ca: "Podcast", es: "Podcast", en: "Podcast" }, title: ep.title, description: ep.description, url: ep.ivoox_url || ep.spotify_url, url_label: { ca: "Escoltar", es: "Escuchar", en: "Listen" } }));
      recent(state.videos, 4).forEach((vd) => auto.push({ id: "auto-video-" + vd.id, date: vd.date, tag: { ca: "YouTube", es: "YouTube", en: "YouTube" }, title: vd.title, description: vd.description, url: "https://www.youtube.com/watch?v=" + vd.id, url_label: { ca: "Mira el vídeo", es: "Ver el vídeo", en: "Watch the video" } }));
      auto.sort((a, b) => (b.date || "").localeCompare(a.date || ""));
      // Deduplicar: el mateix episodi a iVoox i a YouTube, una sola vegada.
      const seen = new Set();
      state.news.auto = auto.filter((n) => {
        const norm = (loc(n.title) || "").toLowerCase().replace(/[^a-z0-9]+/g, " ").trim().slice(0, 40);
        if (!norm || seen.has(norm)) return false;
        seen.add(norm); return true;
      });
    }
    renderAll();
  }

  /* ---------- Filtres ---------- */
  $$(".tab[data-platform]").forEach((b) => b.addEventListener("click", () => {
    $$(".tab[data-platform]").forEach((x) => x.classList.remove("tab--active"));
    b.classList.add("tab--active"); state.podcastPlatform = b.dataset.platform; renderPodcasts();
  }));
  $$(".tab[data-video-cat]").forEach((b) => b.addEventListener("click", () => {
    $$(".tab[data-video-cat]").forEach((x) => x.classList.remove("tab--active"));
    b.classList.add("tab--active"); state.videoCat = b.dataset.videoCat; renderVideos();
  }));
  const debounce = (fn, ms) => { let h; return (...a) => { clearTimeout(h); h = setTimeout(() => fn(...a), ms); }; };
  $("#podcastSearch").addEventListener("input", debounce((e) => { state.podcastQuery = e.target.value; renderPodcasts(); }, 180));
  $("#videoSearch").addEventListener("input", debounce((e) => { state.videoQuery = e.target.value; renderVideos(); }, 180));
  $("#podcastAllIvoox").href = (CFG.socials && CFG.socials.ivoox) || "#podcast";
  $("#videosChannelBtn").href = (CFG.socials && CFG.socials.youtube) || "#videos";
  $("#appPlayBtn").href = CFG.appPlayUrl || "#app";

  /* ---------- Modal ---------- */
  $$("#videoModal [data-close]").forEach((el) => el.addEventListener("click", closeVideo));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") closeVideo(); });

  /* ---------- Menú mòbil ---------- */
  const burger = $("#burger");
  burger.addEventListener("click", () => {
    const open = $("#nav").classList.toggle("open");
    burger.setAttribute("aria-expanded", String(open));
  });
  $$(".nav__link").forEach((a) => a.addEventListener("click", () => $("#nav").classList.remove("open")));
  // Enllaç actiu en fer scroll
  const sections = ["inici", "quisom", "podcast", "videos", "novetats", "app", "contacte"];
  const onScroll = () => {
    let current = "inici";
    sections.forEach((id) => { const el = document.getElementById(id); if (el && el.getBoundingClientRect().top <= 140) current = id; });
    $$(".nav__link").forEach((a) => a.classList.toggle("nav__link--active", a.getAttribute("href") === "#" + current));
  };
  addEventListener("scroll", onScroll, { passive: true });

  /* ---------- Comptadors ---------- */
  const counterIO = new IntersectionObserver((entries) => {
    entries.forEach((en) => { if (!en.isIntersecting) return; const el = en.target, target = +el.dataset.count; let n = 0; const step = Math.max(1, Math.ceil(target / 40));
      const tick = () => { n = Math.min(target, n + step); el.textContent = n; if (n < target) requestAnimationFrame(tick); }; tick(); counterIO.unobserve(el); });
  }, { threshold: .6 });
  $$("[data-count]").forEach((el) => counterIO.observe(el));

  /* ---------- Reveal ---------- */
  const revealIO = new IntersectionObserver((entries) => entries.forEach((en) => { if (en.isIntersecting) { en.target.classList.add("in"); revealIO.unobserve(en.target); } }), { threshold: .12 });
  $$(".reveal").forEach((el) => revealIO.observe(el));

  /* ---------- Backend gratuito: Google Sheets + Apps Script ---------- */
  function validEmail(v) { return /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v); }
  // POST JSON como text/plain (sin preflight CORS) al Web App de Apps
  // Script. El servidor guarda en Sheets y envía el correo directo.
  async function sendToSheets(type, payload) {
    if (!CFG.googleSheetsWebhookUrl) return false;
    await fetch(CFG.googleSheetsWebhookUrl, {
      method: "POST", mode: "no-cors",
      headers: { "Content-Type": "text/plain;charset=utf-8" },
      body: JSON.stringify({ type, lang, at: new Date().toISOString(), ...payload }),
    });
    return true;
  }
  $("#contactForm").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const fd = new FormData(ev.target);
    const msg = $("#contactMsg");
    if (fd.get("company")) return; // honeypot
    const name = String(fd.get("name") || "").trim(), email = String(fd.get("email") || "").trim(), text = String(fd.get("message") || "").trim();
    if (!name || !validEmail(email) || !text) { msg.className = "form__msg err"; msg.textContent = t("contact.err"); return; }
    const subjectLabel = $("#contactSubject").selectedOptions[0].textContent;
    const body = `${text}\n\n— ${name} (${email})`;
    // Envío directo: Apps Script guarda la consulta y envía el correo.
    try {
      if (await sendToSheets("contact", { name, email, subject: subjectLabel, message: text })) {
        msg.className = "form__msg ok"; msg.textContent = t("contact.okSent"); ev.target.reset(); return;
      }
    } catch { /* cau al mode mailto */ }
    try { localStorage.setItem("bpc_contact_queue", JSON.stringify({ name, email, subject: subjectLabel, message: text, at: new Date().toISOString() })); } catch {}
    window.location.href = `mailto:${encodeURIComponent(CFG.contactEmail || "")}?subject=${encodeURIComponent("[Web] " + subjectLabel)}&body=${encodeURIComponent(body)}`;
    msg.className = "form__msg ok"; msg.textContent = t("contact.ok");
  });

  /* ---------- Newsletter ---------- */
  $("#newsletterForm").addEventListener("submit", async (ev) => {
    ev.preventDefault();
    const email = $("#nlEmail").value.trim();
    const msg = $("#nlMsg");
    if (!validEmail(email)) { msg.className = "form__msg err"; msg.textContent = t("newsletter.err"); return; }
    // Suscripción directa: Apps Script la guarda en la hoja Suscriptores.
    try {
      if (await sendToSheets("newsletter", { email, source: "web" })) {
        msg.className = "form__msg ok"; msg.textContent = t("newsletter.okSent"); $("#nlEmail").value = ""; return;
      }
    } catch { /* cau al mode local */ }
    try {
      const list = JSON.parse(localStorage.getItem("bpc_subscribers") || "[]");
      if (!list.includes(email)) list.push(email);
      localStorage.setItem("bpc_subscribers", JSON.stringify(list));
    } catch {}
    msg.className = "form__msg ok";
    msg.textContent = t("newsletter.ok") + " " + t("newsletter.demo");
    $("#nlEmail").value = "";
  });

  /* ---------- Arranque ---------- */
  socialLinks($("#aboutSocials")); socialLinks($("#contactSocials")); socialLinks($("#footerSocials"));
  applyLang(lang, false);
  initData();
})();
