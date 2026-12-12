"""Holt das amtliche Luftbild (DOP20, Bayerische Vermessungsverwaltung, CC BY 4.0)
fuer die Altstadt-Route und schreibt die Kartenkonfiguration fuer die App.

Ergebnis:
  app/map.json           Dienstadresse, Layername, unterstuetzte Projektionen, Namensnennung
  app/sat/overview.jpg   Uebersichtsluftbild exakt im Ausschnitt der Radar-Karte (BOX unten)
"""
import json, re, sys, urllib.parse, urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
URL = "https://geoservices.bayern.de/od/wms/dop/v1/dop20"
ATTR = "Datenquelle: Bayerische Vermessungsverwaltung, www.geodaten.bayern.de (CC BY 4.0)"
# Muss zur BOX in app/app-template.html passen (lon0, lat0, lon1, lat1)
BOX = (11.5730, 48.1340, 11.5824, 48.14256)
W, H = 880, 1200


def get(params):
    url = URL + "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"User-Agent": "stadtrallye-filmrolle/1.0"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return r.read(), r.headers.get("Content-Type", "")


def main():
    cap, _ = get({"SERVICE": "WMS", "REQUEST": "GetCapabilities", "VERSION": "1.1.1"})
    text = cap.decode("utf-8", "replace")
    names = re.findall(r"<Name>([^<]+)</Name>", text)
    layers = [n for n in names if n.upper() != "WMS"]
    srs = sorted(set(re.findall(r"<(?:SRS|CRS)>([^<]+)</(?:SRS|CRS)>", text)))
    print("Layer:", layers)
    print("SRS:", srs[:30])
    # Farbbild bevorzugen
    pick = next((n for n in layers if re.search(r"dop20c?$", n) and "cir" not in n.lower() and "grau" not in n.lower()), None)
    pick = pick or next((n for n in layers if "dop" in n.lower()), layers[0] if layers else None)
    if not pick:
        sys.exit("Kein Layer gefunden")
    print("Gewaehlt:", pick)

    sat = ROOT / "app" / "sat"
    sat.mkdir(parents=True, exist_ok=True)
    img, ctype = get({
        "SERVICE": "WMS", "VERSION": "1.1.1", "REQUEST": "GetMap", "LAYERS": pick, "STYLES": "",
        "SRS": "EPSG:4326", "BBOX": ",".join(map(str, BOX)), "WIDTH": W, "HEIGHT": H,
        "FORMAT": "image/jpeg",
    })
    if not ctype.startswith("image"):
        print(img[:800].decode("utf-8", "replace"))
        sys.exit("GetMap lieferte kein Bild")
    (sat / "overview.jpg").write_bytes(img)
    print("overview.jpg", len(img), "Bytes")

    cfg = {"url": URL, "layer": pick, "version": "1.1.1", "srs": srs, "layers": layers,
           "attribution": ATTR, "box": BOX}
    (ROOT / "app" / "map.json").write_text(json.dumps(cfg, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
