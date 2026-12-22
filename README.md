# Bojos Pel Cine 🎬

Web oficial de **Bojos Pel Cine** — podcast de cinema en català des de 2021.
Recomanem bones pel·lícules de plataforma i de cinema, de tots els gèneres i
èpoques. *Salut i metratge!*

- Idioma per defecte: **català**, amb ESP i ENG.
- Podcast a [Spotify](https://open.spotify.com/show/7KiGwDvF6c9iWWSPo8Qhdc)
  i [iVoox](https://www.ivoox.com/podcast-bojospelcine_sq_f11313064_1.html),
  vídeos a [YouTube](https://www.youtube.com/@bojospelcine) i
  [Instagram](https://www.instagram.com/bojospelcine/).

## Arrencar en local

```bash
python3 -m http.server 8080
# http://localhost:8080
```

## Publicar (gratis)

Fusiona la branca a `main` i activa **Settings → Pages → GitHub Actions**:
el workflow `.github/workflows/pages.yml` desplega la web automàticament.

## Manteniment

- Textos i idiomes: `js/i18n.js` · Enllaços i correu: `js/config.js`
- Episodis: `data/podcasts.json` · Vídeos: `data/videos.json`
- Novetats: `data/news.json` (bloc `manual`)
- Automatització RSS: `config/feeds.json` + `scripts/sync_content.py`
- Newsletter: `scripts/newsletter.py`

Detalls complets: **[GUIA_DESPLEGAMENT.md](GUIA_DESPLEGAMENT.md)**.
