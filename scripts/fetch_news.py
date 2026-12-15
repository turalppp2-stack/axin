#!/usr/bin/env python3
"""Xəbər lentlərini (RSS) oxuyur və site/data/news.json faylını yeniləyir.

Yalnız Python standart kitabxanası. GitHub Actions hər 15 dəqiqədən bir işlədir.
Müəllif hüququna görə tam mətn götürülmür: başlıq, lentin öz qısa təsviri
(ən çox ~220 simvol), mənbə adı, şəkil ünvanı və orijinala keçid.
"""
import email.utils
import gzip
import hashlib
import html
import json
import re
import sys
import unicodedata
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
CONFIG = ROOT / "scripts" / "feeds.json"
OUT = ROOT / "site" / "data" / "news.json"
BODIES = ROOT / ".bodies.json"
UA = "Mozilla/5.0 (compatible; AxinNewsBot/1.0; RSS reader)"
MAX_BYTES = 6 * 1024 * 1024
SNIPPET = 220

NS = {
    "media": "http://search.yahoo.com/mrss/",
    "atom": "http://www.w3.org/2005/Atom",
    "content": "http://purl.org/rss/1.0/modules/content/",
    "dc": "http://purl.org/dc/elements/1.1/",
}

# Saytdakı bölmələr
CATS = ["azerbaycan", "dunya", "iqtisadiyyat", "idman", "texno", "heyat"]

# Lentin öz kateqoriya adı -> bizim bölmə (kiçik hərflə, hissə uyğunluğu)
CAT_MAP = [
    ("idman", "idman"), ("futbol", "idman"),
    ("dünya", "dunya"), ("dunya", "dunya"), ("amerika", "dunya"), ("asiya", "dunya"),
    ("avropa", "dunya"), ("afrika", "dunya"), ("region", "dunya"), ("rusiya", "dunya"),
    ("türkiyə", "dunya"), ("iran", "dunya"), ("gürcüstan", "dunya"), ("ermənistan", "dunya"),
    ("maliyyə", "iqtisadiyyat"), ("iqtisad", "iqtisadiyyat"), ("biznes", "iqtisadiyyat"),
    ("sənaye", "iqtisadiyyat"), ("energet", "iqtisadiyyat"), ("infrastruktur", "iqtisadiyyat"),
    ("ask", "iqtisadiyyat"), ("bank", "iqtisadiyyat"), ("neft", "iqtisadiyyat"), ("aqrar", "iqtisadiyyat"),
    ("ikt", "texno"), ("texnolog", "texno"), ("elm", "texno"), ("hi-tech", "texno"), ("avto", "texno"),
    ("mədəniyyət", "heyat"), ("şou", "heyat"), ("sağlam", "heyat"), ("maraqlı", "heyat"),
    ("magazin", "heyat"), ("həyat", "heyat"), ("turizm", "heyat"), ("təhsil", "heyat"),
    ("siyasət", "azerbaycan"), ("rəsmi", "azerbaycan"), ("ölkə", "azerbaycan"), ("aktual", "azerbaycan"),
    ("cəmiyyət", "azerbaycan"), ("hadisə", "azerbaycan"), ("xarici siyasət", "azerbaycan"),
    ("analitika", "azerbaycan"), ("qarabağ", "azerbaycan"), ("hərbi", "azerbaycan"), ("fərdi", "azerbaycan"),
]

WORLD_WORDS = ["abş", "tramp", "putin", "rusiya", "ukrayna", "zelenski", "çin", "israil", "iran",
               "avropa", "britaniya", "fransa", "almaniya", "türkiyə", "ərdoğan", "hindistan",
               "yaponiya", "koreya", "venesuela", "hizbullah", "həmas", "nato", "bmt", "kreml"]
AZ_WORDS = ["azərbaycan", "bakı", "əliyev", "qarabağ", "milli məclis", "nazirlik", "naxçıvan",
            "sumqayıt", "gəncə", "azal", "socar", "manat"]
SPORT_WORDS = ["futbol", "qarabağ fk", "çempion", "messi", "ronaldo", "uefa", "olimpiya", "güləş"]


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": UA,
        "Accept": "application/rss+xml, application/xml;q=0.9, */*;q=0.5",
        "Accept-Encoding": "gzip",
    })
    with urllib.request.urlopen(req, timeout=25) as r:
        data = r.read(MAX_BYTES + 1)
        if len(data) > MAX_BYTES:
            raise ValueError("lent çox böyükdür")
        if r.headers.get("Content-Encoding") == "gzip":
            data = gzip.decompress(data)
    return data


def strip_html(s):
    if not s:
        return ""
    s = re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", s)
    s = re.sub(r"<[^>]+>", " ", s)
    s = html.unescape(s)
    s = s.replace("\xa0", " ")
    return re.sub(r"\s+", " ", s).strip()


def snippet(s, title=""):
    s = strip_html(s)
    if not s or azlower(s) == azlower(title):
        return ""
    s = s.rstrip(" .…")
    if len(s) > SNIPPET:
        cut = s[:SNIPPET]
        cut = cut[: cut.rfind(" ")] if " " in cut else cut
        return cut.rstrip(" ,;:-—") + "…"
    return s + ("." if s[-1:] not in ".!?\"»" else "")


def parse_date(s):
    if not s:
        return None
    s = s.strip()
    try:
        d = email.utils.parsedate_to_datetime(s)
    except (TypeError, ValueError):
        d = None
    if d is None:
        try:
            d = datetime.fromisoformat(s.replace("Z", "+00:00"))
        except ValueError:
            return None
    if d.tzinfo is None:
        d = d.replace(tzinfo=timezone(timedelta(hours=4)))  # Bakı vaxtı
    return d.astimezone(timezone.utc)


def fix_url(u, base):
    if not u:
        return ""
    u = html.unescape(u.strip())
    if u.startswith("//"):
        u = "https:" + u
    elif u.startswith("/"):
        m = re.match(r"(https?://[^/]+)", base)
        u = (m.group(1) if m else "") + u
    if not re.match(r"https?://", u):
        return ""
    return u.replace("http://", "https://", 1)


def text(el, path):
    x = el.find(path, NS)
    return (x.text or "").strip() if x is not None and x.text else ""


def find_image(it, desc_html, base):
    for enc in it.findall("enclosure"):
        if (enc.get("type") or "image").startswith("image") and enc.get("url"):
            return fix_url(enc.get("url"), base)
    for tag in ("media:content", "media:thumbnail", "media:group/media:content"):
        for m in it.findall(tag, NS):
            if m.get("url") and (m.get("medium", "image") == "image"):
                return fix_url(m.get("url"), base)
    m = re.search(r'<img[^>]+src=["\']([^"\']+)', desc_html or "")
    return fix_url(m.group(1), base) if m else ""


def azlower(s):
    """Azərbaycan dilinə uyğun kiçik hərf: İ->i, I->ı."""
    return (s or "").replace("İ", "i").replace("I", "ı").lower()


def map_cat(raw, title):
    r = azlower(raw)
    for key, cat in CAT_MAP:
        if key in r:
            return cat
    t = azlower(title)
    if any(w in t for w in SPORT_WORDS):
        return "idman"
    world = any(w in t for w in WORLD_WORDS)
    az = any(w in t for w in AZ_WORDS)
    if world and not az:
        return "dunya"
    return "azerbaycan"


def parse_feed(data, feed):
    root = ET.fromstring(data)
    base = feed["url"]
    items = []
    if root.tag.endswith("feed"):  # Atom
        entries = root.findall("atom:entry", NS)
        for e in entries:
            link = ""
            for l in e.findall("atom:link", NS):
                if l.get("rel", "alternate") == "alternate":
                    link = l.get("href", "")
            raw = {
                "title": text(e, "atom:title"), "link": link,
                "date": text(e, "atom:published") or text(e, "atom:updated"),
                "desc": text(e, "atom:summary"), "cat": "",
                "image": "",
            }
            c = e.find("atom:category", NS)
            if c is not None:
                raw["cat"] = c.get("term", "")
            items.append(raw)
    else:  # RSS 2.0
        for it in root.iter("item"):
            desc = text(it, "description")
            items.append({
                "title": text(it, "title"),
                "link": text(it, "link") or text(it, "guid"),
                "date": text(it, "pubDate") or text(it, "dc:date"),
                "desc": desc,
                "full": text(it, "content:encoded"),  # yalnız yenidən yazmaq üçün, sayta düşmür
                "cat": text(it, "category"),
                "image": find_image(it, desc, base),
            })
    out = []
    for r in items:
        title = strip_html(r["title"])
        link = fix_url(r["link"], base)
        if not title or not link:
            continue
        d = parse_date(r["date"])
        out.append({
            "id": hashlib.sha1(link.encode()).hexdigest()[:12],
            "title": title,
            "summary": snippet(r["desc"], title),
            "url": link,
            "image": r["image"] if not re.search(r"/(thunk|noimage|no-image|default)[^/]*$", r["image"] or "") else "",
            "source": feed["name"],
            "sourceId": feed["id"],
            "cat": map_cat(r["cat"], title),
            "rawCat": strip_html(r["cat"])[:40],
            "time": (d or datetime.now(timezone.utc)).strftime("%Y-%m-%dT%H:%M:%SZ"),
            "_body": strip_html(r.get("full") or r["desc"])[:6000],
        })
    return out


def norm_words(t):
    t = unicodedata.normalize("NFKC", azlower(t))
    t = re.sub(r"[^\w\s]", " ", t)
    stop = {"və", "ilə", "bu", "bir", "da", "də", "ki", "üçün", "video", "foto", "yeni"}
    return {w[:6] for w in t.split() if len(w) > 2 and w not in stop}


def dedupe(items):
    """Eyni hadisəni yazan müxtəlif saytları bir kartda birləşdirir."""
    items.sort(key=lambda x: x["time"], reverse=True)
    kept = []
    for it in items:
        w = norm_words(it["title"])
        twin = None
        for k in kept:
            kw = k["_w"]
            if not w or not kw:
                continue
            common = len(w & kw)
            overlap = common / min(len(w), len(kw))
            if common >= 4 and overlap >= 0.7 and abs(_ts(k) - _ts(it)) < 36 * 3600:
                twin = k
                break
        if twin is None:
            it["_w"] = w
            it.setdefault("also", [])
            kept.append(it)
        elif it["sourceId"] != twin["sourceId"] and it["url"] not in [a["url"] for a in twin["also"]]:
            twin["also"].append({"source": it["source"], "url": it["url"]})
            if not twin.get("image") and it.get("image"):
                twin["image"] = it["image"]
            if not twin.get("summary") and it.get("summary"):
                twin["summary"] = it["summary"]
    for k in kept:
        k.pop("_w", None)
    return kept


def _ts(it):
    return datetime.strptime(it["time"], "%Y-%m-%dT%H:%M:%SZ").timestamp()


def main(argv):
    cfg = json.loads(CONFIG.read_text(encoding="utf-8"))
    now = datetime.now(timezone.utc)
    old = []
    if OUT.exists():
        try:
            old = json.loads(OUT.read_text(encoding="utf-8")).get("items", [])
        except ValueError:
            old = []
    fresh, status = [], []
    for f in cfg["feeds"]:
        if not f.get("enabled"):
            continue
        try:
            got = parse_feed(fetch(f["url"]), f)
            fresh += got
            status.append({"source": f["name"], "ok": True, "count": len(got)})
            log(f"OK   {f['name']}: {len(got)}")
        except Exception as e:  # bir lent xəta versə, qalanları davam edir
            status.append({"source": f["name"], "ok": False, "error": str(e)[:120]})
            log(f"XƏTA {f['name']}: {e}")

    if not fresh and old:
        log("Heç bir lent cavab vermədi; köhnə xəbərlər saxlanılır.")
    cutoff = now - timedelta(hours=cfg.get("keep_hours", 48))
    future = now + timedelta(minutes=30)
    by_url = {}
    for it in old:  # köhnələr (also siyahısı sıfırlanır, yenidən hesablanır)
        it = {k: v for k, v in it.items() if k != "also"}
        if "src_title" in it:  # rewrite.py-nin yazdığı başlıq yox, orijinal götürülür
            it["title"] = it.pop("src_title")
            it["summary"] = it.pop("src_summary", "")
        by_url[it["url"]] = it
    for it in fresh:
        by_url[it["url"]] = it
    items = []
    for it in by_url.values():
        t = datetime.strptime(it["time"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=timezone.utc)
        if t < cutoff:
            continue
        if t > future:
            it["time"] = now.strftime("%Y-%m-%dT%H:%M:%SZ")
        if not cfg.get("show_images", True):
            it["image"] = ""
        items.append(it)
    items = dedupe(items)[: cfg.get("max_items", 300)]
    # Orijinal tam mətn yalnız müvəqqəti fayla yazılır (repoya və sayta düşmür)
    bodies = {}
    for it in items:
        b = it.pop("_body", "")
        if b:
            bodies[it["url"]] = b
    BODIES.write_text(json.dumps(bodies, ensure_ascii=False), encoding="utf-8")
    data = {
        "updated": now.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "count": len(items),
        "sources": status,
        "items": items,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(data, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    log(f"Yazıldı: {len(items)} xəbər -> {OUT}")
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
