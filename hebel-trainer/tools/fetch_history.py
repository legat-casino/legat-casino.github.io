#!/usr/bin/env python3
"""Lädt die echten Tagesschlusskurse des letzten Jahres für alle Basiswerte von Lever Republic
und schreibt sie kompakt nach hebel-trainer/history.json.

Quelle: Yahoo Finance (Chart-API), ersatzweise Stooq (CSV). Kein API-Schlüssel nötig.
Werte, für die keine Quelle antwortet, fehlen einfach; die App zeigt dann nur ihren eigenen Verlauf.
Aufruf: python3 fetch_history.py <ausgabedatei>
"""
import csv, io, json, sys, time, datetime, urllib.request, urllib.error
from concurrent.futures import ThreadPoolExecutor

T0 = time.time()
DEADLINE = 8 * 60  # Sekunden, danach wird mit dem Vorhandenen gespeichert
ERR = {}

# id: (Yahoo-Symbol, Stooq-Symbol)
DE = "ads air alv bas bayn bei bmw bnr cbk con dbk db1 dhl dte dtg eoan fre fme g1a hnr1 hei hen3 hot ifx mbg mrk mtx muv2 qia rhm rwe sap g24 sie enr shl sy1 vow3 vna zal ndx1".split()
US = "aapl nvda tsla msft amzn googl meta avgo amd intc mu asml arm qcom mrvl pltr nflx cost csco adbe crwd pypl shop abnb mstr spcx rklb nbis crwv sndk ttwo".split()
SYM = {
    "dax": ("^GDAXI", "^dax"), "mdax": ("^MDAXI", "^mdx"), "spx": ("^GSPC", "^spx"), "ndq": ("^IXIC", "^ndq"),
    "btc": ("BTC-USD", "btcusd"), "gold": ("GC=F", "xauusd"), "silv": ("SI=F", "xagusd"), "oil": ("CL=F", "cl.f"),
}
for i in DE: SYM[i] = (i.upper() + ".DE", i + ".de")
for i in US: SYM[i] = (i.upper(), i + ".us")
STOOQ_FIRST = {"gold", "silv"}  # Spotpreise statt Futures

UA = {"User-Agent": "Mozilla/5.0 (X11; Linux x86_64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124 Safari/537.36"}


def get(url, tries=2):
    host = url.split("/")[2]
    for k in range(tries):
        if time.time() - T0 > DEADLINE:
            return None
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=12) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            ERR[host] = "HTTP %d" % e.code
            if e.code in (400, 401, 403, 404):
                return None
        except Exception as e:
            ERR[host] = type(e).__name__ + ": " + str(e)[:80]
        time.sleep(1 + 2 * k)
    return None


def yahoo(sym):
    raw = None
    for h in ("query1", "query2"):
        raw = get("https://%s.finance.yahoo.com/v8/finance/chart/%s?range=1y&interval=1d" % (h, urllib.request.quote(sym)), tries=1)
        if raw:
            break
    if not raw:
        return None
    try:
        r = json.loads(raw)["chart"]["result"][0]
        ts, cl = r["timestamp"], r["indicators"]["quote"][0]["close"]
    except Exception:
        return None
    out = [(t, c) for t, c in zip(ts, cl) if c is not None]
    return out or None


def stooq(sym):
    raw = get("https://stooq.com/q/d/l/?s=%s&i=d" % urllib.request.quote(sym))
    if not raw or b"Date" not in raw[:40]:
        return None
    cut = datetime.date.today() - datetime.timedelta(days=372)
    out = []
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8", "replace"))):
        try:
            d = datetime.date.fromisoformat(row["Date"])
            if d < cut:
                continue
            t = int(datetime.datetime(d.year, d.month, d.day, 17, 30, tzinfo=datetime.timezone.utc).timestamp())
            out.append((t, float(row["Close"])))
        except Exception:
            continue
    return out or None


def one(item):
    aid, (ys, ss) = item
    order = [("stooq", stooq, ss), ("yahoo", yahoo, ys)] if aid in STOOQ_FIRST else [("yahoo", yahoo, ys), ("stooq", stooq, ss)]
    for name, fn, s in order:
        try:
            rows = fn(s)
        except Exception:
            rows = None
        if rows and len(rows) >= 5:
            rows.sort()
            print("%-5s %-5s %3d Tage, letzter Schluss %s" % (aid, name, len(rows), rows[-1][1]), flush=True)
            return aid, name, rows
    print("%-5s keine Daten" % aid, flush=True)
    return aid, None, None


def main(path):
    try:
        old = json.load(open(path, encoding="utf-8")).get("d", {})
    except Exception:
        old = {}
    data, src = {}, {}
    with ThreadPoolExecutor(max_workers=8) as ex:
        for aid, name, rows in ex.map(one, SYM.items()):
            if rows:
                data[aid] = {"t": [int(t) for t, _ in rows], "c": [float("%.6g" % c) for _, c in rows]}
                src[aid] = name
            elif aid in old:
                data[aid] = old[aid]  # letzten bekannten Stand behalten
                src[aid] = "alt"
    out = {"updated": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "src": src, "d": data}
    with open(path, "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, separators=(",", ":"))
    missing = sorted(set(SYM) - set(data))
    print("Werte mit Verlauf: %d von %d in %ds" % (len(data), len(SYM), time.time() - T0))
    if missing:
        print("Ohne Daten:", ", ".join(missing))
    if ERR:
        print("Letzte Fehler je Quelle:", ERR)
    if not data:
        sys.exit("Keine Quelle erreichbar.")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "history.json")
