# Guía de despliegue y mantenimiento — Bojos Pel Cine

> Web estática, **gratuita** (GitHub Pages), sin servidor ni base de datos.
> Todo el contenido se edita en archivos JSON y se publica con un `git push`.

---

## 1. Qué tienes ya hecho

| Parte | Estado |
|---|---|
| Diseño idéntico a tu captura (hero oscuro, logo circular turquesa, estadísticas) | ✅ |
| Idioma por defecto **catalán**, conmutador CAT / ESP / ENG (se guarda tu elección) | ✅ |
| Sección *Qui som*: miembros, secciones del programa y línea de tiempo | ✅ |
| Podcast: embed de Spotify + tarjetas desde `data/podcasts.json`, filtros y buscador | ✅ |
| Vídeos: destacado + rejilla con reproductor YouTube, filtros y buscador | ✅ |
| Novedades: editoriales (`data/news.json`) + automáticas (último podcast/vídeo) | ✅ |
| App Film Info: sección con botón a Google Play (pendiente de tu enlace real) | ✅ |
| Contacto: formulario con anti-spam; abre tu correo o Formspree si lo conectas | ✅ |
| Newsletter: suscripción + script `scripts/newsletter.py` (dry-run por defecto) | ✅ |
| Automatización: GitHub Actions sincroniza RSS y despliega la web | ✅ |

**Datos reales usados:** Instagram [@bojospelcine](https://www.instagram.com/bojospelcine/),
YouTube [@bojospelcine](https://www.youtube.com/@bojospelcine), Spotify
[show 7KiGwDvF6c9iWWSPo8Qhdc](https://open.spotify.com/show/7KiGwDvF6c9iWWSPo8Qhdc) e
iVoox [podcast 1313064](https://www.ivoox.com/podcast-bojospelcine_sq_f11313064_1.html).
Los episodios y vídeos de ejemplo son los publicados en esas plataformas
(temporada 7, Sitges, TerrorMolins, entrevistas…).

---

## 2. Publicar la web gratis (GitHub Pages) — 10 minutos

1. **Fusiona esta rama en `main`** (en GitHub: *Pull requests → New pull request*
   desde `arena/2a99498f-bojospelcine` a `main` → *Merge*).
2. Ve a **Settings → Pages** del repositorio.
3. En *Build and deployment → Source* elige **GitHub Actions**.
4. Hecho. El workflow `.github/workflows/pages.yml` despliega solo.
   Tu web quedará en `https://kthuluh.github.io/BojosPelCine/`.

> Si prefieres otro alojamiento estático gratuito: **Netlify Drop** o
> **Cloudflare Pages** — sube la carpeta entera (o conecta el repo) y listo.

### Dominio propio (opcional, ~1 €/mes)
Compra `bojospelcine.cat` (o `.es`) en cualquier registrador, crea un archivo
`CNAME` en la raíz del repo con el dominio y añade el registro `CNAME`
en tu DNS apuntando a `kthuluh.github.io`. GitHub Pages activa HTTPS solo.

---

## 3. Qué tienes que cambiar sí o sí (2 minutos)

Archivo **`js/config.js`**:

1. `contactEmail` — tu correo real (ahora es `hola@bojospelcine.cat` de ejemplo).
2. `appPlayUrl` — el enlace **real** de la ficha de Film Info en Google Play
   (ahora apunta a una búsqueda, para que nadie reciba un 404).
3. `facebook` — el enlace exacto de tu página de Facebook si lo tienes.

El resto (Spotify, iVoox, Instagram, YouTube) ya está verificado.

---

## 4. Mantenimiento diario: casi ninguno

### Añadir una novedad
Edita **`data/news.json` → `manual`**: copia un bloque, cambia `id`, `date`,
`título` y `description` (en `ca`/`es`/`en`; si falta alguna, se usa el catalán),
`url` y `url_label`. Guarda y haz `git push`. La web la muestra sola.

### Podcast y vídeos automáticos
Cada día a las 08:00 UTC el workflow **Sincronizar podcast y vídeos** ejecuta
`scripts/sync_content.py` y, si hay cambios, los sube solo. Para activarlo,
pon en **`config/feeds.json`** las URLs RSS:

- **iVoox:** en la página de tu podcast, pulsa el botón **RSS** y pega la URL.
- **YouTube:** necesitas el `channel_id` (`UC…`), no el `@handle`:
  abre `youtube.com/@bojospelcine` → botón **RSS** de la página del canal, o
  inspecciona la página y busca `channel_id`. Pega
  `https://www.youtube.com/feeds/videos.xml?channel_id=UC…`.

Si un feed falla, el script **no toca nada** y la web sigue con los datos
anteriores. Mientras tanto, puedes editar a mano `data/podcasts.json` y
`data/videos.json` (mismo formato). Para probar: `python3 scripts/sync_content.py --dry-run`.

### Cambiar textos / idiomas
Todo el texto fijo está en **`js/i18n.js`** (3 idiomas). Si añades una clave,
añádela en los tres.

---

## 5. Contacto y newsletter sin backend (gratis)

### Formulario de contacto
- **Sin configurar:** al enviar, se abre el correo del visitante con el mensaje
  ya redactado. Funciona siempre, sin coste.
- **Con Formspree (recomendado, gratis hasta 50 envíos/mes):**
  1. Crea una cuenta en [formspree.io](https://formspree.io) y un formulario.
  2. Pega el endpoint (`https://formspree.io/f/xxxxxxx`) en `formspreeEndpoint`
     de `js/config.js`. El formulario empezará a enviarte los mensajes por correo.

### Newsletter automática
La web guarda las suscripciones en el navegador (modo demo). Para enviar de
verdad, el plan es:

1. Recoge los correos en un **`subscribers.csv`** (capçalera: `email`) — por
   ejemplo exportándolo de Formspree o de tu hoja de cálculo.
2. El workflow **Newsletter** genera el boletín desde `data/news.json` +
   último podcast/vídeo. Por defecto es **dry-run**: solo crea una vista
   previa y **no envía nada**.
3. Para enviar, añade en **Settings → Secrets and variables → Actions** los
   secretos `SMTP_HOST`, `SMTP_PORT`, `SMTP_USER`, `SMTP_PASSWORD`, `MAIL_FROM`
   (Gmail con contraseña de aplicación, o Brevo — ambos tienen nivel gratuito)
   y ejecuta el workflow manualmente con *send = true*.
4. **Cadencia:** el workflow está en `cron: "0 9 */7 * *"` = **cada 7 días**.
   Cámbialo por `"0 9 */3 * *"` (cada 3 días) o `"0 9 * * 1"` (cada lunes).
   Prueba local: `python3 scripts/newsletter.py` (vista previa, sin enviar).

> Alternativa aún más simple: usa **Mailchimp / Brevo** con su formulario
> embebido y pon su endpoint en `newsletterEndpoint` de `js/config.js`.
> El código ya lo soporta.

---

## 6. Comprobaciones rápidas

```bash
python3 -m http.server 8080   # visita http://localhost:8080
python3 scripts/sync_content.py --dry-run
python3 scripts/newsletter.py  # genera newsletter-preview.html
```

Recuerda: **nunca** subas contraseñas ni claves al repo. Usa solo *Secrets*
de GitHub Actions para el SMTP.

*Salut i metratge! 🎬*
