"""Sammelt Archivbilder und heutige Fotos von Wikimedia Commons, mit Lizenzangaben.

Ergebnis:
  media/commons/<n>.jpg      Bild, max. 1600 px breit
  media/commons/index.json   Titel, Datum, Urheber, Lizenz, Beschreibung, Quelle
  media/commons/sheet_*.jpg  Kontaktbogen zur Auswahl
"""
import json, re, time, urllib.parse, urllib.request
from pathlib import Path
from io import BytesIO

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "media" / "commons"
API = "https://commons.wikimedia.org/w/api.php"
UA = {"User-Agent": "stadtrallye-filmrolle/1.0 (https://github.com/markus-walter-ai/game)"}

CATEGORIES = [
    "Beer Hall Putsch", "Bürgerbräukeller", "Feldherrnhalle", "Ludwigsbrücke (Munich)",
    "Isartor (Munich)", "Odeonsplatz (Munich)", "Hyperinflation in the Weimar Republic",
    "Bayerisches Hauptstaatsarchiv", "Viscardigasse",
]
SEARCHES = [
    "Hitler-Putsch München 1923", "Hitlerputsch 1923", "Bundesarchiv Hitler-Putsch",
    "Feldherrnhalle 1923", "Feldherrnhalle Odeonsplatz", "Ludwigsbrücke München historisch",
    "Isartor München Tal", "Marienplatz München 1923", "Mariensäule Marienplatz",
    "Residenzstraße München", "Kriegsministerium Ludwigstraße München", "Hitler-Ludendorff-Prozess 1924",
    "Bürgerbräukeller München", "Inflation 1923 Banknote Milliarden", "Gedenktafel Landespolizei Residenz",
    "Stoßtrupp Hitler 1923", "Kampfbund München 1923",
]
PER = 20


def api(**p):
    p.update(format="json", formatversion=2)
    url = API + "?" + urllib.parse.urlencode(p)
    for _ in range(3):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception as e:
            print("Retry", e); time.sleep(3)
    return {}


def titles():
    seen = []
    for c in CATEGORIES:
        d = api(action="query", list="categorymembers", cmtitle="Category:" + c, cmtype="file", cmlimit=PER)
        for m in d.get("query", {}).get("categorymembers", []):
            seen.append((m["title"], "Kategorie: " + c))
    for q in SEARCHES:
        d = api(action="query", list="search", srsearch=q, srnamespace=6, srlimit=PER)
        for m in d.get("query", {}).get("search", []):
            seen.append((m["title"], "Suche: " + q))
    out, done = [], set()
    for t, why in seen:
        if t not in done and re.search(r"\.(jpe?g|png|tiff?)$", t, re.I):
            done.add(t); out.append((t, why))
    return out


def clean(html):
    return re.sub(r"\s+", " ", re.sub(r"<[^>]+>", "", html or "")).strip()


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    items = []
    tl = titles()
    print(len(tl), "Dateien gefunden")
    for i in range(0, len(tl), 25):
        chunk = tl[i:i + 25]
        d = api(action="query", titles="|".join(t for t, _ in chunk), prop="imageinfo",
                iiprop="url|extmetadata|size", iiurlwidth=1600)
        why = dict(chunk)
        for pg in d.get("query", {}).get("pages", []):
            ii = (pg.get("imageinfo") or [{}])[0]
            if not ii.get("thumburl"):
                continue
            md = ii.get("extmetadata", {})
            g = lambda k: clean(md.get(k, {}).get("value", ""))
            n = len(items) + 1
            try:
                req = urllib.request.Request(ii["thumburl"], headers=UA)
                raw = urllib.request.urlopen(req, timeout=60).read()
                im = Image.open(BytesIO(raw)).convert("RGB")
                im.save(OUT / f"{n:03d}.jpg", quality=86)
            except Exception as e:
                print("Fehler", pg["title"], e); continue
            items.append({"n": n, "title": pg["title"], "why": why.get(pg["title"], ""),
                          "date": g("DateTimeOriginal"), "author": g("Artist"), "credit": g("Credit"),
                          "license": g("LicenseShortName"), "license_url": g("LicenseUrl"),
                          "description": g("ImageDescription")[:500], "size": [ii.get("width"), ii.get("height")],
                          "source": ii.get("descriptionurl")})
            print(n, pg["title"], "|", g("LicenseShortName"))
            time.sleep(0.3)
    (OUT / "index.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    # Kontaktboegen, 24 Bilder je Bogen
    for s in range(0, len(items), 24):
        sheet = Image.new("RGB", (6 * 260, 4 * 230), "white"); dr = ImageDraw.Draw(sheet)
        for k, it in enumerate(items[s:s + 24]):
            im = Image.open(OUT / f"{it['n']:03d}.jpg"); im.thumbnail((250, 200))
            x, y = (k % 6) * 260 + 5, (k // 6) * 230 + 5
            sheet.paste(im, (x, y)); dr.text((x, y + 203), f"{it['n']} {it['title'][5:40]}", fill="black")
        sheet.save(OUT / f"sheet_{s // 24 + 1}.jpg", quality=80)


if __name__ == "__main__":
    main()
