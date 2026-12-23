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
| Contacto + newsletter: backend gratuito Google Sheets + Apps Script (sin Formspree); el contacto se envía directo desde tu Gmail | ✅ |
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

### Novedades automáticas (diarias)
Cada día a las 08:00 UTC el workflow **Sincronizar podcast y vídeos**
regenera el bloque `auto` de **`data/news.json`** con los episodios de
iVoox y los vídeos de YouTube de los **últimos 90 días** (hasta 4 de
cada fuente; si quedan menos de 2, los 2 más recientes). No hace falta
tocarlo: si publicas un episodio o vídeo, aparece en Novedades al día
siguiente como máximo. La ventana se ajusta con `news_window_days` en
`config/feeds.json`. Instagram no tiene RSS: sus publicaciones entran
como vídeo cuando las cruzas como Short, o añádelas a mano (abajo).

### Añadir una novedad manual
Edita **`data/news.json` → `manual`**: copia un bloque, cambia `id`, `date`,
`título` y `description` (en `ca`/`es`/`en`; si falta alguna, se usa el catalán),
`url` y `url_label`. Guarda y haz `git push`. La web la muestra sola.
Puedes añadir también `"expires": "2027-02-01"` para que la novedad
**desaparezca automáticamente** al pasar esa fecha.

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

## 5. Contacto y newsletter: base de datos gratuita (Google Sheets) + envío directo

Ya **no necesitas Formspree**. Todo va a una **Google Sheet gratuita**
(pestañas *Suscriptores* y *Consultas*) a través de un **Apps Script**
que incluye el repo en `backend/apps-script/Code.gs`. El formulario de
contacto **envía el correo directamente** desde tu Gmail con `MailApp`
(a `bojospelcine@gmail.com`, con «Responder» al visitante) y lo guarda
en la hoja. La newsletter lee los suscriptores de esa misma hoja y
envía **directamente desde el mismo Gmail**
(`bojospelcine@gmail.com`) por SMTP. Brevo queda solo como respaldo.

### Paso 1 — Crear la base de datos (5 min, una sola vez)

1. Con tu cuenta de Google, crea una **Google Sheet** nueva, p. ej.
   «Bojos Pel Cine — Datos».
2. **Extensiones → Apps Script** y pega el contenido de
   `backend/apps-script/Code.gs` (sustituyendo el `Code.gs` vacío).
3. Comprueba `OWNER_EMAIL` (debe ser tu correo de destino) y, si quieres,
   `SPREADSHEET_ID` (el ID de la URL de la hoja). Si lo dejas vacío, se
   usa la hoja vinculada al script.
4. **Implementar → Nueva implementación → Aplicación web**:
   - Descripción: «Bojos Pel Cine web»
   - Ejecutar como: **tu cuenta**
   - Quién tiene acceso: **Cualquiera** ← importante
5. **Copiar URL** de la aplicación web.

### Paso 2 — Conectar la web

Pega esa URL en `js/config.js`:

```js
googleSheetsWebhookUrl: "https://script.google.com/macros/s/AKfyc…/exec",
```

Haz `git push`. Ya está: el formulario de contacto envía el correo
directo y la newsletter se guarda en la pestaña *Suscriptores* (sin
duplicados). Mientras la URL esté vacía, la web sigue en modo demo
local (guarda en el navegador y abre el correo).

### Paso 3 — Newsletter automática

1. Crea una **contraseña de aplicación** de Gmail (solo una vez):
   - Activa la **verificación en 2 pasos** en la cuenta
     `bojospelcine@gmail.com` (myaccount.google.com → Seguridad).
   - Ve a **Google → Seguridad → Contraseñas de aplicación** →
     crea una (nombre: «Bojos Pel Cine newsletter»). Te dará un código
     de **16 caracteres** (p. ej. `abcd efgh ijkl mnop`): úsalo tal cual,
     sin espacios, como `SMTP_PASSWORD`. Nunca uses tu contraseña normal.
2. En **Settings → Secrets and variables → Actions** crea:
   - `NEWSLETTER_CSV_URL` = la URL del Paso 1 **+ `?format=csv&sheet=Suscriptores`**
   - `SMTP_HOST` = `smtp.gmail.com`
   - `SMTP_PORT` = `587`
   - `SMTP_USER` = `bojospelcine@gmail.com`
   - `SMTP_PASSWORD` = la contraseña de aplicación de 16 caracteres
   - `MAIL_FROM` = `bojospelcine@gmail.com`
   - (Opcional, solo respaldo) `BREVO_API_KEY` + `BREVO_SENDER_EMAIL`
     si algún día quieres enviar más de ~500 correos/día.
3. Ejecuta **Actions → Newsletter → Run workflow → send = true** para
   probarla, o déjala en automático: el workflow está en
   `cron: "0 9 */7 * *"` = **cada 7 días**. Cambia el cron por
   `"0 9 */3 * *"` (cada 3 días) o `"0 9 * * 1"` (cada lunes).
4. Por defecto es **dry-run**: genera `newsletter-preview.html` sin
   enviar nada. Prueba local: `python3 scripts/newsletter.py`.

> Sin datos en la hoja, `scripts/newsletter.py` también acepta un
> `subscribers.csv` local como respaldo.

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
