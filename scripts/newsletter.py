#!/usr/bin/env python3
"""Newsletter de Bojos Pel Cine (només biblioteca estàndard).

Genera un butlletí HTML amb les novetats de data/news.json, el
darrer episodi i el darrer vídeo. Per defecte FA UN DRY-RUN:
escriu newsletter-preview.html i NO envia res.

Destinataris (en aquest ordre de prioritat):
  1. NEWSLETTER_CSV_URL — export CSV de la pestanya Suscriptores de
     Google Sheets, ex.: <URL del Web App>?format=csv&sheet=Suscriptores
     (vegeu backend/apps-script/Code.gs).
  2. subscribers.csv local (capçalera: email).

Enviament (amb --send i SEND_NEWSLETTER=1):
  - Brevo (gratis, 300 correus/dia): BREVO_API_KEY + BREVO_SENDER_EMAIL
  - o SMTP (Gmail amb contrasenya d'aplicació): SMTP_HOST, SMTP_PORT,
    SMTP_USER, SMTP_PASSWORD, MAIL_FROM

Ús:  python3 scripts/newsletter.py [--dry-run] [--send]
"""
import csv, io, json, os, smtplib, ssl, sys, urllib.request
from email.message import EmailMessage
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

def load(path, default):
    try: return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception: return default

def loc(v, lang="ca"):
    return v.get(lang) or v.get("ca") or v.get("es") or v.get("en") or "" if isinstance(v, dict) else (v or "")

def build_html():
    news = load(ROOT / "data" / "news.json", {"manual": [], "auto": []})
    pods = load(ROOT / "data" / "podcasts.json", {"episodes": []}).get("episodes", [])
    vids = load(ROOT / "data" / "videos.json", {"videos": []}).get("videos", [])
    items = sorted(list(news.get("manual", [])) + list(news.get("auto", [])), key=lambda x: x.get("date", ""), reverse=True)[:5]
    blocks = "".join(
        f'<h2 style="color:#00e5a0;font-family:sans-serif">{loc(i.get("title"))}</h2>'
        f'<p style="font-family:sans-serif;color:#333">{loc(i.get("description"))}</p>'
        + (f'<p><a href="{i.get("url","#")}" style="color:#00b87e;font-weight:bold">Veure més →</a></p>' if i.get("url") else "")
        for i in items)
    ep = pods[0] if pods else None
    vd = vids[0] if vids else None
    extra = ""
    if ep: extra += f'<h2 style="color:#00e5a0;font-family:sans-serif">🎧 Darrer episodi: {loc(ep.get("title"))}</h2><p style="font-family:sans-serif"><a href="{ep.get("ivoox_url","#")}">Escolta-ho a iVoox</a> · <a href="{ep.get("spotify_url","#")}">Escolta-ho a Spotify</a></p>'
    if vd: extra += f'<h2 style="color:#00e5a0;font-family:sans-serif">▶ Darrer vídeo: {loc(vd.get("title"))}</h2><p style="font-family:sans-serif"><a href="https://www.youtube.com/watch?v={vd.get("id","")}">Mira-ho a YouTube</a></p>'
    return f"""<!doctype html><html lang="ca"><body style="background:#04120f;padding:24px">
<div style="max-width:640px;margin:auto;background:#fff;border-radius:16px;padding:32px">
<p style="font-family:sans-serif;letter-spacing:3px;color:#00b87e;font-weight:bold">BOJOS PEL CINE · SALUT I METRATGE!</p>
{extra}{blocks}
<hr><p style="font-family:sans-serif;color:#999;font-size:12px">Bojos Pel Cine · Podcast de cinema des de 2021.<br>Per donar-te de baixa, respon a aquest correu amb «BAIXA».</p>
</div></body></html>"""

def emails_from_csv_text(text):
    rows = list(csv.DictReader(io.StringIO(text)))
    if not rows: return []
    key = next((k for k in rows[0] if k.strip().lower() == "email"), None)
    if not key:
        print(f"[newsletter] El CSV no té columna 'email' (columnes: {list(rows[0])}).", file=sys.stderr); return []
    seen, out = set(), []
    for r in rows:
        addr = (r.get(key) or "").strip().lower()
        if "@" in addr and addr not in seen: seen.add(addr); out.append(addr)
    return out

def load_subscribers():
    url = os.environ.get("NEWSLETTER_CSV_URL", "").strip()
    if url:
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (BojosPelCine-newsletter)"})
            with urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context()) as r:
                text = r.read().decode("utf-8-sig")
            print(f"[newsletter] Suscriptores des de NEWSLETTER_CSV_URL ({url[:80]}…).")
            return emails_from_csv_text(text)
        except Exception as e:
            print(f"[newsletter] No s'ha pogut baixar NEWSLETTER_CSV_URL ({e}).", file=sys.stderr)
    subs_path = ROOT / "subscribers.csv"
    if not subs_path.exists():
        print("[newsletter] Sense NEWSLETTER_CSV_URL ni subscribers.csv local. No s'envia res.", file=sys.stderr); return []
    print("[newsletter] Suscriptores des de subscribers.csv local.")
    return emails_from_csv_text(subs_path.read_text(encoding="utf-8-sig"))

def send_via_brevo(emails, html):
    key, sender = os.environ["BREVO_API_KEY"], os.environ["BREVO_SENDER_EMAIL"]
    for addr in emails:
        payload = json.dumps({
            "sender": {"name": "Bojos Pel Cine", "email": sender},
            "to": [{"email": addr}],
            "subject": "Bojos Pel Cine — Salut i metratge!",
            "htmlContent": html,
            "textContent": "Visita la web per veure les novetats.",
        }).encode()
        req = urllib.request.Request("https://api.brevo.com/v3/smtp/email", data=payload,
            headers={"api-key": key, "Content-Type": "application/json", "Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=30, context=ssl.create_default_context()) as r:
            print(f"[newsletter] Brevo → {addr}: {r.status}")

def send_via_smtp(emails, html):
    host, port = os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port) as s:
        s.starttls(); s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        for addr in emails:
            m = EmailMessage(); m["From"] = os.environ.get("MAIL_FROM", os.environ["SMTP_USER"])
            m["To"] = addr; m["Subject"] = "Bojos Pel Cine — Salut i metratge!"
            m.set_content("Versió de text: visita la web per veure les novetats."); m.add_alternative(html, "html")
            s.send_message(m)
            print(f"[newsletter] SMTP → {addr}")

def main():
    send = "--send" in sys.argv and os.environ.get("SEND_NEWSLETTER") == "1"
    html = build_html()
    (ROOT / "newsletter-preview.html").write_text(html, encoding="utf-8")
    print("[newsletter] Vista prèvia escrita a newsletter-preview.html")
    emails = load_subscribers()
    print(f"[newsletter] Destinataris: {len(emails)}")
    if not send:
        print("[newsletter] DRY-RUN: no s'envia res. Afegeix --send + SEND_NEWSLETTER=1 i les variables SMTP de Gmail (o BREVO_*)."); return
    if os.environ.get("SMTP_HOST"):
        send_via_smtp(emails, html)  # Gmail directament (mètode preferit)
    elif os.environ.get("BREVO_API_KEY") and os.environ.get("BREVO_SENDER_EMAIL"):
        send_via_brevo(emails, html)
    else:
        print("[newsletter] Falta el transport: posa SMTP_HOST (Gmail) o BREVO_API_KEY+BREVO_SENDER_EMAIL.", file=sys.stderr)
        sys.exit(2)
    print("[newsletter] Enviat!")

if __name__ == "__main__":
    main()
