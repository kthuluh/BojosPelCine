#!/usr/bin/env python3
"""Sincronització automàtica de Bojos Pel Cine (només biblioteca estàndard).

Llegeix config/feeds.json i actualitza:
  data/podcasts.json  — des del RSS de iVoox (si hi ha feed)
  data/videos.json   — des del feed Atom de YouTube (channel_id)
  data/news.json     — regenera el bloc «auto» amb el darrer
                       episodi i el darrer vídeo.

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
from datetime import datetime, timezone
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

def fetch(url, timeout=25):
    if not url: return None
    try:
        req = urllib.request.Request(url, headers=UA)
        with urllib.request.urlopen(req, timeout=timeout, context=ssl.create_default_context()) as r:
            return r.read()
    except Exception as e:
        print(f"[sync] ATENCIÓ: no s'ha pogut baixar {url} ({e}). Es conserva la versió actual.", file=sys.stderr)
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
        desc = first(it, "description", "itunes:summary", "{http://www.itunes.com/dtds/podcast-2.0.dtd}summary") or ""
        date = parse_date(first(it, "pubDate", "date")) or datetime.now(timezone.utc).date().isoformat()
        enc = it.find("enclosure")
        audio = enc.get("url") if enc is not None else None
        did = slug(title) + "-" + date
        old = existing.get(did) or {}
        ep = {
            "id": did,
            "title": old.get("title") or {"ca": title, "es": title, "en": title},
            "description": old.get("description") or {"ca": re.sub(r"<[^>]+>", "", desc)[:600], "es": "", "en": ""},
            "date": date,
            "platform": "both",
            "ivoox_url": link,
            "spotify_url": old.get("spotify_url", "https://open.spotify.com/show/7KiGwDvF6c9iWWSPo8Qhdc"),
        }
        if audio: ep["audio_url"] = audio
        if old.get("duration_min"): ep["duration_min"] = old["duration_min"]
        out.append(ep)
    out.sort(key=lambda e: e["date"], reverse=True)
    return out

def parse_atom_youtube(data, existing):
    NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/feeds/2005"}
    root = ET.fromstring(data)
    out = []
    for e in root.findall("a:entry", NS):
        vid = e.findtext("yt:videoId", namespaces=NS) or ""
        title = e.findtext("a:title", namespaces=NS) or ""
        if not vid or not title: continue
        date = parse_date(e.findtext("a:published", namespaces=NS) or "") or datetime.now(timezone.utc).date().isoformat()
        cat = (e.findtext("a:category", namespaces=NS) or "").lower()
        old = existing.get(vid) or {}
        out.append({
            "id": vid,
            "title": old.get("title") or {"ca": title, "es": title, "en": title},
            "description": old.get("description") or {"ca": "", "es": "", "en": ""},
            "date": date,
            "category": old.get("category") or ("short" if "short" in cat else "podcast"),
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
                videos["videos"] = parsed[:max_items]
                videos["updated"] = datetime.now(timezone.utc).date().isoformat()
                save_json(data_dir / "videos.json", videos, dry)
            else: print("[sync] El feed de YouTube no contenia vídeos vàlids.", file=sys.stderr)
        except Exception as e: print(f"[sync] Feed de YouTube invàlid ({e}).", file=sys.stderr)

    # Novetats automàtiques: darrer episodi + darrer vídeo.
    auto = []
    if podcasts.get("episodes"):
        ep = podcasts["episodes"][0]
        auto.append({"id": "auto-podcast-" + ep["id"], "date": ep["date"], "tag": {"ca": "Podcast", "es": "Podcast", "en": "Podcast"}, "title": ep["title"], "description": ep["description"], "url": ep.get("ivoox_url", ""), "url_label": {"ca": "Escoltar", "es": "Escuchar", "en": "Listen"}})
    if videos.get("videos"):
        vd = videos["videos"][0]
        auto.append({"id": "auto-video-" + vd["id"], "date": vd["date"], "tag": {"ca": "YouTube", "es": "YouTube", "en": "YouTube"}, "title": vd["title"], "description": vd["description"], "url": "https://www.youtube.com/watch?v=" + vd["id"], "url_label": {"ca": "Mira el vídeo", "es": "Ver el vídeo", "en": "Watch the video"}})
    if auto:
        news["auto"] = auto
        news["updated"] = datetime.now(timezone.utc).date().isoformat()
        save_json(data_dir / "news.json", news, dry)
    print("[sync] Fet. Si no hi havia feeds, els JSON actuals s'han conservat.")

if __name__ == "__main__":
    main()
