/**
 * BOJOS PEL CINE — Backend gratuito (Google Sheets + Apps Script)
 * ---------------------------------------------------------------
 * Qué hace:
 *  1. Recibe los formularios de la web (newsletter y contacto).
 *  2. Guarda cada registro en Google Sheets (base de datos gratuita):
 *       - Pestaña "Suscriptores": fecha, email, origen, idioma, estado
 *       - Pestaña "Consultas":   fecha, nombre, email, asunto, mensaje
 *  3. El formulario de contacto ENVIa directamente un correo a
 *     OWNER_EMAIL desde tu Gmail (MailApp), sin Formspree ni servicios
 *     de pago. El remitente del correo es el visitante (replyTo).
 *  4. doGet(?format=csv&sheet=Suscriptores) exporta una pestaña como
 *     CSV para que scripts/newsletter.py lea los suscriptores.
 *
 * Instalación (5 minutos, ver GUIA_DESPLEGAMENT.md §5):
 *  1. Crea una Google Sheet nueva (p. ej. "Bojos Pel Cine - Datos").
 *  2. Extensiones → Apps Script → pega este archivo como Code.gs.
 *  3. Si quieres fijar la hoja: pon su ID en SPREADSHEET_ID (la URL
 *     de la hoja: /spreadsheets/d/<ID>/edit). Si lo dejas vacío, se
 *     usa la hoja a la que está vinculado el script.
 *  4. Implementar → Nueva implementación → tipo "Aplicación web",
 *     acceso: "Cualquiera" → Copiar URL.
 *  5. Pega esa URL en js/config.js → googleSheetsWebhookUrl.
 *  6. Para la newsletter: secret NEWSLETTER_CSV_URL =
 *     <URL> + "?format=csv&sheet=Suscriptores"
 *
 * Seguridad: sin clave (la URL actúa de endpoint). El script valida
 * formato de email, evita duplicados y bloquea con LockService.
 * No pongas aquí contraseñas: MailApp usa tu cuenta de Google.
 */

var OWNER_EMAIL = 'bojospelcine@gmail.com'; // ← correo que recibe las consultas
var SPREADSHEET_ID = '';                     // ← vacío = hoja vinculada al script
var SHEET_SUBSCRIBERS = 'Suscriptores';
var SHEET_CONTACT = 'Consultas';

function getSpreadsheet_() {
  return SPREADSHEET_ID ? SpreadsheetApp.openById(SPREADSHEET_ID)
                        : SpreadsheetApp.getActiveSpreadsheet();
}

function getSheet_(name, headers) {
  var ss = getSpreadsheet_();
  var sh = ss.getSheetByName(name);
  if (!sh) {
    sh = ss.insertSheet(name);
    sh.appendRow(headers);
    sh.setFrozenRows(1);
  }
  return sh;
}

function jsonOut_(obj) {
  return ContentService
    .createTextOutput(JSON.stringify(obj))
    .setMimeType(ContentService.MimeType.JSON);
}

function validEmail_(v) {
  return typeof v === 'string' && /^[^\s@]+@[^\s@]+\.[^\s@]{2,}$/.test(v.trim());
}

/** POST desde la web: { type: "newsletter" | "contact", ... } */
function doPost(e) {
  var lock = LockService.getScriptLock();
  if (!lock.tryLock(10000)) {
    return jsonOut_({ ok: false, error: 'busy' });
  }
  try {
    var data = JSON.parse((e.postData && e.postData.contents) || '{}');
    var now = new Date().toISOString();

    if (data.type === 'newsletter') {
      var email = String(data.email || '').trim().toLowerCase();
      if (!validEmail_(email)) return jsonOut_({ ok: false, error: 'bad_email' });
      var sh = getSheet_(SHEET_SUBSCRIBERS, ['Fecha', 'Email', 'Origen', 'Idioma', 'Estado']);
      var emails = sh.getRange(2, 2, Math.max(1, sh.getLastRow() - 1), 1).getValues().flat();
      if (emails.indexOf(email) !== -1) return jsonOut_({ ok: true, duplicate: true });
      sh.appendRow([now, email, data.source || 'web', data.lang || '', 'activa']);
      return jsonOut_({ ok: true });
    }

    if (data.type === 'contact') {
      var name = String(data.name || '').trim();
      var email2 = String(data.email || '').trim();
      var subject = String(data.subject || 'Consulta web').trim();
      var message = String(data.message || '').trim();
      if (!name || !validEmail_(email2) || !message) {
        return jsonOut_({ ok: false, error: 'bad_contact' });
      }
      getSheet_(SHEET_CONTACT, ['Fecha', 'Nombre', 'Email', 'Asunto', 'Mensaje', 'Estado'])
        .appendRow([now, name, email2, subject, message, 'nueva']);
      // Envío directo: llega a OWNER_EMAIL y "Responder" va al visitante.
      MailApp.sendEmail({
        to: OWNER_EMAIL,
        subject: '[Web Bojos Pel Cine] ' + subject,
        body: message + '\n\n— ' + name + ' <' + email2 + '>\nEnviado el ' + now + ' desde la web.',
        replyTo: email2,
        name: 'Web Bojos Pel Cine'
      });
      return jsonOut_({ ok: true });
    }

    return jsonOut_({ ok: false, error: 'unknown_type' });
  } catch (err) {
    return jsonOut_({ ok: false, error: String(err) });
  } finally {
    lock.releaseLock();
  }
}

/** GET ?format=csv&sheet=Suscriptores → la pestaña como CSV (para newsletter.py). */
function doGet(e) {
  var p = (e && e.parameter) || {};
  if (String(p.format || '').toLowerCase() === 'csv') {
    var sh = getSpreadsheet_().getSheetByName(p.sheet || SHEET_SUBSCRIBERS);
    if (!sh) return jsonOut_({ ok: false, error: 'sheet_not_found' });
    var rows = sh.getDataRange().getValues();
    var csv = rows.map(function (r) {
      return r.map(function (c) {
        var s = String(c == null ? '' : c);
        return /[",\n]/.test(s) ? '"' + s.replace(/"/g, '""') + '"' : s;
      }).join(',');
    }).join('\n');
    return ContentService.createTextOutput(csv)
      .setMimeType(ContentService.MimeType.CSV);
  }
  return jsonOut_({ ok: true, service: 'Bojos Pel Cine — backend', status: 'online' });
}
