#!/usr/bin/env python3
"""Pobiera kanały iCal (Airbnb, Alohacamp, Slowhop, DogInclusive), łączy je per domek
i zapisuje site/data/busy.json (same zajęte noce, bez danych gości).
Adresy URL NIGDY nie trafiają do repo: czytane ze zmiennych środowiskowych
ICAL_WYSPA / ICAL_STAJNIA / ICAL_DOM_W_LESIE (jeden URL w linii)
albo lokalnie z pliku wskazanego w ICAL_FILE (linie: "<domek> <źródło> <url>")."""
import os, sys, json, re, datetime as dt, urllib.request

OUT = os.path.join(os.path.dirname(__file__), "..", "site", "data", "busy.json")
CABINS = {"wyspa": "ICAL_WYSPA", "stajnia": "ICAL_STAJNIA", "dom-w-lesie": "ICAL_DOM_W_LESIE"}
FILE_KEYS = {"wyspa": "wyspa", "stajnia": "stajnia", "domwlesie": "dom-w-lesie", "dom-w-lesie": "dom-w-lesie"}

def sources():
    src = {c: [] for c in CABINS}
    f = os.environ.get("ICAL_FILE")
    if f:
        for line in open(f, encoding="utf8"):
            p = line.split()
            if len(p) == 3 and p[0] in FILE_KEYS and p[2].startswith("http"):
                src[FILE_KEYS[p[0]]].append(p[2])
    for c, env in CABINS.items():
        for u in os.environ.get(env, "").split():
            if u.startswith("http"): src[c].append(u)
    return src

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 (kalendarz-sync)"})
    with urllib.request.urlopen(req, timeout=40) as r:
        txt = r.read().decode("utf-8", "replace")
    if "BEGIN:VCALENDAR" not in txt:
        raise ValueError("to nie jest iCal")
    return txt

def parse_date(val):
    m = re.search(r"(\d{4})(\d{2})(\d{2})", val)
    return dt.date(int(m[1]), int(m[2]), int(m[3])) if m else None

def parse(txt):
    """Zwraca listę [od, do) – do wyłączone (jak DTEND w iCal)."""
    txt = re.sub(r"\r?\n[ \t]", "", txt)  # składanie linii
    out = []
    for ev in re.findall(r"BEGIN:VEVENT(.*?)END:VEVENT", txt, re.S):
        if re.search(r"^STATUS:CANCELLED", ev, re.M): continue
        s = re.search(r"^DTSTART[^:\n]*:(\S+)", ev, re.M)
        e = re.search(r"^DTEND[^:\n]*:(\S+)", ev, re.M)
        if not s: continue
        a = parse_date(s[1]); b = parse_date(e[1]) if e else None
        if not b or b <= a: b = a + dt.timedelta(days=1)
        out.append((a, b))
    return out

def merge(ranges):
    ranges = sorted(ranges); res = []
    for a, b in ranges:
        if res and a <= res[-1][1]: res[-1][1] = max(res[-1][1], b)
        else: res.append([a, b])
    return res

def main():
    today = dt.date.today()
    horizon = today + dt.timedelta(days=640)
    try: old = json.load(open(OUT))
    except Exception: old = {"cabins": {}}
    cabins, ok_any, any_fail = {}, False, False
    for c, urls in sources().items():
        allr, failed = [], False
        for i, u in enumerate(urls, 1):
            try:
                r = parse(fetch(u)); allr += r
                print(f"{c} feed#{i}: {len(r)} wydarzeń")
            except Exception as ex:
                failed = any_fail = True
                print(f"{c} feed#{i}: BŁĄD ({type(ex).__name__})", file=sys.stderr)
        if urls and not failed:
            m = [x for x in merge(allr) if x[1] > today and x[0] < horizon]
            cabins[c] = [[a.isoformat(), b.isoformat()] for a, b in m]; ok_any = True
        else:  # któryś feed padł: zachowaj poprzednie dane, nie pokazuj fałszywych "wolnych"
            cabins[c] = old.get("cabins", {}).get(c, [])
            print(f"{c}: zachowano poprzednie dane", file=sys.stderr)
    if not ok_any:
        print("Żaden domek nie zsynchronizowany – nie nadpisuję pliku", file=sys.stderr); sys.exit(1)
    # 'updated' = dzisiaj tylko gdy wszystkie feedy się udały; inaczej zostaje stara data
    # (widget po 3 dniach bez synchronizacji pokaże ostrzeżenie)
    data = {"updated": old.get("updated", today.isoformat()) if any_fail else today.isoformat(), "cabins": cabins}
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    json.dump(data, open(OUT, "w"), indent=1)

if __name__ == "__main__": main()
