#!/usr/bin/env python3
"""Newsletter de Bojos Pel Cine (només biblioteca estàndard).

Llegeix subscribers.csv (capçalera: email) i genera un butlletí HTML
amb les novetats de data/news.json, el darrer episodi i el darrer
vídeo. Per defecte FA UN DRY-RUN: escriu newsletter-preview.html i
NO envia res. Per enviar de veritat calen les variables d'entorn
SMTP (ex.: Gmail amb contrasenya d'aplicació, o Brevo, tots gratis
en el seu nivell bàsic):

  SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD, MAIL_FROM, SEND_NEWSLETTER=1

Ús:  python3 scripts/newsletter.py [--dry-run] [--send]
"""
import csv, json, os, smtplib, sys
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

def main():
    send = "--send" in sys.argv and os.environ.get("SEND_NEWSLETTER") == "1"
    html = build_html()
    (ROOT / "newsletter-preview.html").write_text(html, encoding="utf-8")
    print("[newsletter] Vista prèvia escrita a newsletter-preview.html")
    subs_path = ROOT / "subscribers.csv"
    if not subs_path.exists():
        print("[newsletter] No hi ha subscribers.csv (capçalera: email). No s'envia res.", file=sys.stderr); return
    emails = [r["email"].strip() for r in csv.DictReader(subs_path.open(encoding="utf-8")) if r.get("email", "").strip()]
    print(f"[newsletter] Destinataris: {len(emails)}")
    if not send:
        print("[newsletter] DRY-RUN: no s'envia res. Afegeix --send i les variables SMTP per enviar."); return
    host, port = os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port) as s:
        s.starttls(); s.login(os.environ["SMTP_USER"], os.environ["SMTP_PASSWORD"])
        for addr in emails:
            m = EmailMessage(); m["From"] = os.environ.get("MAIL_FROM", os.environ["SMTP_USER"])
            m["To"] = addr; m["Subject"] = "Bojos Pel Cine — Salut i metratge!"
            m.set_content("Versió de text: visita la web per veure les novetats."); m.add_alternative(html, "html")
            s.send_message(m)
    print("[newsletter] Enviat!")

if __name__ == "__main__":
    main()
