#!/usr/bin/env python3
"""Sincronització automàtica de Bojos Pel Cine (només biblioteca estàndard).

Llegeix config/feeds.json i actualitza:
  data/podcasts.json  — des del RSS de iVoox (si hi ha feed)
  data/videos.json   — des del feed Atom de YouTube (channel_id)
  data/news.json     — regenera el bloc «auto» amb els episodis i
                       vídeos dels darrers `news_window_days` dies
                       (defecte: 90; vegeu config/feeds.json).

SEGURETAT: si un feed no respon o és invàlid, el script NO toca
aquest fitxer i acaba amb codi 0. La web mai es trenca per una
sincronització fallida. Les entrades manuals existents es
conserven quan comparteixen id amb una del feed.

Ús:  python3 scripts/sync_content.py [--dry-run]
Variables d'entorn (prioritat sobre config/feeds.json):
  IVOOX_RSS, YOUTUBE_RSS
"""
import json, os, re, ssl, sys, unicodedata
import urllib.request, xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from email.utils import parsedate_to_datetime
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
UA = {"User-Agent": "BojosPelCine-sync/1.0 (+https://github.com/kthuluh/BojosPelCine)"}

def slug(s):
    s = unicodedata.normalize("NFKD", s or "").encode("ascii", "ignore").decode()
    s = re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")
    return (s or "item")[:60]

def parse_date(raw):
    if not raw: return None
    try: return parsedate_to_datetime(raw).astimezone(timezone.utc).date().isoformat()
    except Exception: pass
    m = re.search(r"(\d{4})-(\d{2})-(\d{2})", raw)
    if m: return f"{m.group(1)}-{m.group(2)}-{m.group(3)}"
    for fmt in ("%Y-%m-%dT%H:%M:%S%z", "%Y-%m-%dT%H:%M:%SZ", "%Y-%m-%d"):
        try: return datetime.strptime(raw, fmt).date().isoformat()
        except Exception: continue
    return None

BROWSER_UA = "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/126.0 Safari/537.36"
# YouTube rebutja (403 / pàgina de consentiment) els user-agents de bot:
# provem primer un navegador, després l'agent del bot.
USER_AGENTS = [BROWSER_UA, UA["User-Agent"]]

def fetch(url, timeout=25):
    if not url: return None
    last = None
    for ua in USER_AGENTS:
        try:
            req = urllib.request.Request(url, headers={
                "User-Agent": ua,
                "Accept": "application/atom+xml, application/rss+xml, text/xml, application/xml, */*",
                "Accept-Language": "ca,es;q=0.9,en;q=0.8",
            })
            with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
                data = r.read()
                print(f"[sync] {r.status} {r.headers.get('Content-Type','?')} · {len(data)} bytes · {url}")
                if data.strip().startswith((b"<", b"<?xml")):
                    return data
                print(f"[sync] Resposta no-XML (primeros 200 bytes): {data[:200]!r}", file=sys.stderr)
        except Exception as e:
            last = e
            print(f"[sync] Intent amb UA {ua[:40]}… fallit: {e}", file=sys.stderr)
    print(f"[sync] ATENCIÓ: no s'ha pogut baixar {url} ({last}). Es conserva la versió actual.", file=sys.stderr)
    return None

def guess_category(title):
    """El feed Atom de YouTube no porta categories: heurística pel títol."""
    t = (title or "").strip()
    if t.startswith("#"):
        return "short"
    if "entrevista" in t.lower():
        return "entrevista"
    return "podcast"

def parse_duration_min(raw):
    if not raw: return None
    parts = raw.strip().split(":")
    try:
        if len(parts) == 3: secs = int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])
        elif len(parts) == 2: secs = int(parts[0]) * 60 + int(parts[1])
        else: secs = int(float(parts[0]))
        return max(1, round(secs / 60))
    except Exception:
        return None

def load_json(path, default):
    try: return json.loads(Path(path).read_text(encoding="utf-8"))
    except Exception: return default

def save_json(path, data, dry):
    if dry:
        print(f"[sync] (dry-run) {path} NO escrit:\n" + json.dumps(data, ensure_ascii=False, indent=2)[:2000]); return
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"[sync] Actualitzat {path}")

def first(elem, *names):
    for n in names:
        v = elem.find(n)
        if v is not None and v.text: return v.text.strip()
    return None

def parse_rss_podcasts(data, existing):
    root = ET.fromstring(data)
    chan = root.find("channel"); items = chan.findall("item") if chan is not None else []
    out = []
    for it in items:
        title = first(it, "title") or ""
        if not title: continue
        link = first(it, "link") or ""
        summ = it.find("{http://www.itunes.com/dtds/podcast-2.0.dtd}summary")
        desc = (summ.text.strip() if summ is not None and summ.text else "") or first(it, "description") or ""
        date = parse_date(first(it, "pubDate", "date")) or datetime.now(timezone.utc).date().isoformat()
        enc = it.find("enclosure")
        audio = enc.get("url") if enc is not None else None
        did = slug(title) + "-" + date
        old = existing.get(did) or {}
        dur_el = it.find("{http://www.itunes.com/dtds/podcast-2.0.dtd}duration")
        duration_min = parse_duration_min(dur_el.text if dur_el is not None else None) or old.get("duration_min")
        ep = {
            "id": did,
            "title": old.get("title") or {"ca": title, "es": title, "en": title},
            "description": old.get("description") or {"ca": re.sub(r"<[^>]+>", "", desc).strip()[:900], "es": "", "en": ""},
            "date": date,
            "platform": "both",
            "ivoox_url": link,
            "spotify_url": old.get("spotify_url", "https://open.spotify.com/show/7KiGwDvF6c9iWWSPo8Qhdc"),
        }
        if audio: ep["audio_url"] = audio
        if duration_min: ep["duration_min"] = duration_min
        out.append(ep)
    out.sort(key=lambda e: e["date"], reverse=True)
    return out

def _local_text(elem, name):
    """Text del primer fill amb aquest nom local, ignorant el namespace.

    El feed de YouTube declara yt="http://www.youtube.com/xml/schemas/2015";
    buscar per URI exacta va trencar-se quan YouTube va canviar el namespace
    (no trobava cap videoId i descartava totes les entrades).
    """
    for child in elem:
        if child.tag.rsplit("}", 1)[-1] == name:
            return child.text.strip() if child.text else ""
    return ""

def _desc_text(entry):
    """<media:description> (dins <media:group>) o, si no, <summary>."""
    for el in entry.iter():
        if el.tag.rsplit("}", 1)[-1] == "description" and el.text and el.text.strip():
            return el.text.strip()
    return _local_text(entry, "summary")

def parse_atom_youtube(data, existing):
    root = ET.fromstring(data)
    out = []
    for e in root:
        if e.tag.rsplit("}", 1)[-1] != "entry": continue
        vid = _local_text(e, "videoId")
        title = _local_text(e, "title")
        if not vid or not title: continue
        date = parse_date(_local_text(e, "published")) or datetime.now(timezone.utc).date().isoformat()
        old = existing.get(vid) or {}
        # Descripció real del feed (media:description / summary si existeix)
        desc = _desc_text(e)
        category = guess_category(title)
        if category == "podcast" and old.get("category") in ("entrevista", "short") and old.get("title", {}).get("ca") == title:
            category = old["category"]  # conserva una categoria manual si el títol no canvia
        # La descripció de ca sempre ve del feed (les traduccions es conserven)
        old_desc = old.get("description") or {}
        out.append({
            "id": vid,
            "title": old.get("title") or {"ca": title, "es": title, "en": title},
            "description": {"ca": desc[:600] or old_desc.get("ca", ""), "es": old_desc.get("es", ""), "en": old_desc.get("en", "")},
            "date": date,
            "category": category,
        })
    out.sort(key=lambda v: v["date"], reverse=True)
    return out

def main():
    dry = "--dry-run" in sys.argv
    cfg = load_json(ROOT / "config" / "feeds.json", {})
    ivoox_rss = os.environ.get("IVOOX_RSS") or cfg.get("ivoox_rss") or ""
    youtube_rss = os.environ.get("YOUTUBE_RSS") or cfg.get("youtube_rss") or ""
    max_items = int(cfg.get("max_items", 30))
    data_dir = ROOT / cfg.get("data_dir", "data")

    podcasts = load_json(data_dir / "podcasts.json", {"episodes": []})
    videos = load_json(data_dir / "videos.json", {"videos": []})
    news = load_json(data_dir / "news.json", {"manual": [], "auto": []})

    raw = fetch(ivoox_rss)
    if raw:
        try:
            existing = {e["id"]: e for e in podcasts.get("episodes", [])}
            parsed = parse_rss_podcasts(raw, existing)
            if parsed:
                podcasts["episodes"] = parsed[:max_items]
                podcasts["updated"] = datetime.now(timezone.utc).date().isoformat()
                save_json(data_dir / "podcasts.json", podcasts, dry)
            else: print("[sync] El RSS de iVoox no contenia episodis vàlids.", file=sys.stderr)
        except Exception as e: print(f"[sync] RSS iVoox invàlid ({e}).", file=sys.stderr)

    raw = fetch(youtube_rss)
    if raw:
        try:
            existing = {v["id"]: v for v in videos.get("videos", [])}
            parsed = parse_atom_youtube(raw, existing)
            if parsed:
                print(f"[sync] YouTube: {len(parsed)} vídeos al feed.")
                videos["videos"] = parsed[:max_items]
                videos["updated"] = datetime.now(timezone.utc).date().isoformat()
                save_json(data_dir / "videos.json", videos, dry)
            else:
                print(f"[sync] El feed de YouTube no contenia vídeos vàlids. Primeros 300 bytes: {raw[:300]!r}", file=sys.stderr)
        except Exception as e: print(f"[sync] Feed de YouTube invàlid ({e}).", file=sys.stderr)

    # Novetats automàtiques: episodis i vídeos recents (finestra de
    # 90 dies). Si la finestra queda curta, els 2 més recents de cada
    # font perquè la secció no quedi buida en períodes de calma.
    # Protegit per un try/except: un error aquí no ha d'impedir que
    # es desin podcasts/vídeos ni fer fallar el workflow (la web
    # conserva les novetats anteriors).
    try:
        window_days = int(cfg.get("news_window_days", 90))
        cutoff = (datetime.now(timezone.utc).date() - timedelta(days=window_days)).isoformat()
        def recent(items, n):
            fresh = [x for x in items if (x.get("date") or "") >= cutoff]
            return fresh[:n] if len(fresh) >= 2 else items[:2]
        auto = []
        for ep in recent(podcasts.get("episodes", []), 4):
            auto.append({"id": "auto-podcast-" + ep["id"], "date": ep["date"], "tag": {"ca": "Podcast", "es": "Podcast", "en": "Podcast"}, "title": ep["title"], "description": ep["description"], "url": ep.get("ivoox_url", ep.get("spotify_url", "")), "url_label": {"ca": "Escoltar", "es": "Escuchar", "en": "Listen"}})
        for vd in recent(videos.get("videos", []), 4):
            auto.append({"id": "auto-video-" + vd["id"], "date": vd["date"], "tag": {"ca": "YouTube", "es": "YouTube", "en": "YouTube"}, "title": vd["title"], "description": vd["description"], "url": "https://www.youtube.com/watch?v=" + vd["id"], "url_label": {"ca": "Mira el vídeo", "es": "Ver el vídeo", "en": "Watch the video"}})
        auto.sort(key=lambda x: x.get("date", ""), reverse=True)
        # Nota: el mateix episodi pot aparèixer a iVoox i a YouTube — és
        # intencional (cada plataforma té el seu enllaç), no es filtra.
        if auto:
            news["auto"] = auto
            news["updated"] = datetime.now(timezone.utc).date().isoformat()
            save_json(data_dir / "news.json", news, dry)
    except Exception as e:
        print(f"[sync] ATENCIÓ: no s'han pogut regenerar les novetats ({e}). Es conserva news.json actual.", file=sys.stderr)
    print("[sync] Fet. Si no hi havia feeds, els JSON actuals s'han conservat.")

if __name__ == "__main__":
    main()
