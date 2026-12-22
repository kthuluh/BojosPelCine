/* ============================================================
   BOJOS PEL CINE — CONFIGURACIÓ CENTRAL
   Canvia NOMÉS aquest fitxer (i config/feeds.json per a la
   sincronització automàtica) quan vulguis actualitzar
   enllaços, correus o plataformes. No cal tocar res més.
   ============================================================ */
window.BPC_CONFIG = {
  // --- Xarxes socials (enllaços reals verificats) ---
  socials: {
    instagram: "https://www.instagram.com/bojospelcine/",
    youtube: "https://www.youtube.com/@bojospelcine",
    facebook: "https://www.facebook.com/search/top/?q=Bojos%20Pel%20Cine",
    spotify: "https://open.spotify.com/show/7KiGwDvF6c9iWWSPo8Qhdc",
    ivoox: "https://www.ivoox.com/podcast-bojospelcine_sq_f11313064_1.html",
  },

  // --- Podcast ---
  spotifyShowId: "7KiGwDvF6c9iWWSPo8Qhdc",
  ivooxPodcastId: "1313064",

  // --- Contacte ---
  // ⚠️ CANVIA per un correu real vostre. Mentre sigui aquest,
  // el formulari obrirà el vostre gestor de correu (mailto:).
  contactEmail: "bojospelcine@gmail.com",

  // --- App Film Info (Android) ---
  // ⚠️ CANVIA per l'enllaç REAL de la vostra fitxa de Google Play
  // (ex.: https://play.google.com/store/apps/details?id=LA_TEVA_APP).
  // Ara mateix apunta a una cerca perquè ningú torni un 404.
  appPlayUrl: "https://play.google.com/store/apps/details?id=com.filminfo.app&hl=es",

  // --- Formulari de contacte / newsletter sense backend ---
  // Opció gratuïta: crea un formulari a https://formspree.io i posa
  // aquí l'endpoint (ex.: https://formspree.io/f/xxxxxxx).
  // Si queda buit, la web funciona en mode local (guarda al navegador
  // i obre el correu). Vegeu GUIA_DESPLEGAMENT.md.
  formspreeEndpoint: "",
  newsletterEndpoint: "", // mateix format que formspreeEndpoint

  // --- Sincronització automàtica (vegeu config/feeds.json) ---
  // YouTube: el feed RSS necessita el channel_id (UC...), no el @handle.
  // Per trobar-lo: obre youtube.com/@bojospelcine, fes clic a «RSS»,
  // o inspecciona la pàgina i cerca channel_id. Deixa buit si no
  // vols fer-ho: la web continuarà funcionant amb data/videos.json.
  youtubeChannelId: "https://www.youtube.com/feeds/videos.xml?channel_id=UCKGXProxR-FbaI3k9IohKeg",
};
