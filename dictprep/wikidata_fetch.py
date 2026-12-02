#!/usr/bin/env python3
"""
Fetches CC0 Wikidata labels for sector word lists (rivers, mountains, destinations, birds, animals, designations, villages/places, persons' names, companies).
Runs in GitHub Actions (this sandbox has no network). Labels only (item id + label in ONE language). Wikidata structured data is CC0
(https://www.wikidata.org/wiki/Wikidata:Licensing). Polite use: descriptive User-Agent, one request at a time, backoff on 429/5xx.
Usage: wikidata_fetch.py LANG OUTDIR [discover]
"""
import hashlib, json, sys, time, urllib.parse, urllib.request, datetime
from pathlib import Path

ENDPOINT = "https://query.wikidata.org/sparql"
UA = "BJNF-AI-Keyboard-dictprep/1.0 (https://github.com/BJNFDIGITAL2026/BJNF_AI_Keyboard; label export for CC0 word lists)"
INDIA = "wd:Q668"
# category -> graph pattern binding ?item (QIDs are verified at run time by printing their English labels)
CATS = {
    "river":        "?item wdt:P31/wdt:P279* wd:Q4022 .",
    "mountain":     "?item wdt:P31/wdt:P279* wd:Q8502 .",
    "mountain_range": "?item wdt:P31/wdt:P279* wd:Q46831 .",
    "lake":         "?item wdt:P31/wdt:P279* wd:Q23397 .",
    "island":       "?item wdt:P31/wdt:P279* wd:Q23442 .",
    "waterfall":    "?item wdt:P31/wdt:P279* wd:Q34038 .",
    "national_park": "?item wdt:P31/wdt:P279* wd:Q46169 .",
    "tourist_attraction": "?item wdt:P31/wdt:P279* wd:Q570116 .",
    "world_heritage": "?item wdt:P1435 wd:Q9259 .",
    "temple":       "?item wdt:P31/wdt:P279* wd:Q44539 . ?item wdt:P17 " + INDIA + " .",
    "fort_palace":  "VALUES ?cls { wd:Q57831 wd:Q16560 wd:Q23413 } ?item wdt:P31 ?cls . ?item wdt:P17 " + INDIA + " .",
    "museum":       "?item wdt:P31/wdt:P279* wd:Q33506 . ?item wdt:P17 " + INDIA + " .",
    "bird":         "?item wdt:P171* wd:Q5113 . ?item wdt:P105 wd:Q7432 .",
    "mammal":       "?item wdt:P171* wd:Q7377 . ?item wdt:P105 wd:Q7432 .",
    "reptile_amphibian_fish": "VALUES ?grp { wd:Q10811 wd:Q10908 wd:Q152 } ?item wdt:P171* ?grp . ?item wdt:P105 wd:Q7432 .",
    "insect":       "?item wdt:P171* wd:Q1390 . ?item wdt:P105 wd:Q7432 .",
    "plant_tree":   "?item wdt:P171* wd:Q756 . ?item wdt:P105 wd:Q7432 . ?item wdt:P1843 ?x .",
    "taxon_common_name": "?item wdt:P1843 ?label .",
    "profession":   "?item wdt:P31/wdt:P279* wd:Q28640 .",
    "occupation":   "?item wdt:P31 wd:Q12737077 .",
    "position":     "?item wdt:P31/wdt:P279* wd:Q4164871 .",
    "given_name":   "VALUES ?gn { wd:Q202444 wd:Q12308941 wd:Q11879590 wd:Q3409032 } ?item wdt:P31 ?gn .",
    "family_name":  "?item wdt:P31 wd:Q101352 .",
    "person_india": "?item wdt:P31 wd:Q5 . ?item wdt:P27 " + INDIA + " .",
    "company_india": "?item wdt:P31/wdt:P279* wd:Q4830453 . ?item wdt:P17 " + INDIA + " .",
    "place_village": "?item wdt:P31 wd:Q532 . ?item wdt:P17 " + INDIA + " .",
    "place_town_city": "VALUES ?cls { wd:Q515 wd:Q3957 wd:Q1549591 wd:Q15284 wd:Q1115575 } ?item wdt:P31 ?cls . ?item wdt:P17 " + INDIA + " .",
    "place_settlement_india": "?item wdt:P31/wdt:P279* wd:Q486972 . ?item wdt:P17 " + INDIA + " .",
    "district_state": "VALUES ?cls { wd:Q1149652 wd:Q131541 wd:Q12443800 wd:Q1132541 wd:Q10864048 } ?item wdt:P31 ?cls . ?item wdt:P17 " + INDIA + " .",
}


def sparql(q, timeout=70):
    url = ENDPOINT + "?format=json&query=" + urllib.parse.quote(q)
    for attempt in range(5):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": UA, "Accept": "application/sparql-results+json"})
            with urllib.request.urlopen(req, timeout=timeout) as r:
                raw = r.read()
            return raw
        except urllib.error.HTTPError as e:
            if e.code in (429, 500, 502, 503, 504):
                ra = e.headers.get("Retry-After"); time.sleep(int(ra) if ra and ra.isdigit() else 20 * (attempt + 1)); continue
            raise
        except Exception:
            time.sleep(15 * (attempt + 1))
    return None


def main():
    lang, out = sys.argv[1], Path(sys.argv[2]); out.mkdir(parents=True, exist_ok=True)
    discover = len(sys.argv) > 3 and sys.argv[3] == "discover"
    stats = {}; lines = []
    if discover:     # sanity check of the class ids used above
        ids = sorted({w for p in CATS.values() for w in p.replace("(", " ").split() if w.startswith("wd:Q")})
        q = "SELECT ?i ?l WHERE { VALUES ?i { " + " ".join(ids) + " } ?i rdfs:label ?l FILTER(LANG(?l)='en') }"
        raw = sparql(q)
        if raw:
            for b in json.loads(raw, strict=False)["results"]["bindings"]: print("QID", b["i"]["value"].rsplit("/", 1)[1], "=", b["l"]["value"])
    PAGE = 2500; MAX_PAGES = 80          # paging keeps every response small (large single responses were being cut off) and every request fast
    for cat, pat in CATS.items():
        if cat == "taxon_common_name":
            body = f"SELECT DISTINCT ?item ?label WHERE {{ {pat} FILTER(LANG(?label) = '{lang}') }} ORDER BY ?item"
        else:
            body = f"SELECT DISTINCT ?item ?label WHERE {{ {pat} ?item rdfs:label ?label . FILTER(LANG(?label) = '{lang}') }} ORDER BY ?item"
        t0 = time.time(); got = 0; pages = 0; bad = []; h = hashlib.sha256()
        # try the stable ordered paging first; if the very first page fails (too heavy to sort), retry without ORDER BY and with smaller pages
        for attempt, (q_body, page_size) in enumerate(((body, PAGE), (body.replace(" ORDER BY ?item", ""), 800))):
            got = 0; pages = 0; bad = []; seen_lines = len(lines); stop = False
            for pg in range(MAX_PAGES):
                raw = sparql(f"{q_body} LIMIT {page_size} OFFSET {pg * page_size}", timeout=90)
                if raw is None: bad.append(f"page{pg}:failed/timeout"); break
                try: rows = json.loads(raw, strict=False)["results"]["bindings"]
                except Exception as e: bad.append(f"page{pg}:unparseable"); break
                h.update(raw); pages += 1; got += len(rows)
                for b in rows:
                    lab = " ".join(b["label"]["value"].split())
                    lines.append(f"{cat}\t{b['item']['value'].rsplit('/', 1)[1]}\t{lab}")
                if len(rows) < page_size: stop = True; break
                time.sleep(2)
            else: bad.append(f"stopped at page cap {MAX_PAGES} ({MAX_PAGES * page_size} rows)")
            if got > 0 or attempt == 1 or not bad: break
            del lines[seen_lines:]      # nothing usable from the first attempt: discard and retry lighter
        el = round(time.time() - t0, 1)
        stats[cat] = {"status": "ok" if not bad else "partial" if got else "failed", "rows": got, "pages": pages, "problems": bad, "seconds": el, "responses_sha256": h.hexdigest()}
        print("CAT", cat, got, "pages", pages, bad, el, flush=True)
        time.sleep(2)
    (out / f"{lang}.tsv").write_text("category\tqid\tlabel\n" + "\n".join(lines) + "\n", encoding="utf-8")
    raw_all = (out / f"{lang}.tsv").read_bytes()
    manifest = {"language": lang, "source": "Wikidata (CC0 1.0)", "licence_evidence": "https://www.wikidata.org/wiki/Wikidata:Licensing", "endpoint": ENDPOINT,
                "retrieved": datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"), "label_file_sha256": hashlib.sha256(raw_all).hexdigest(),
                "rows_total": len(lines), "queries": stats, "query_templates": CATS}
    (out / f"{lang}.manifest.json").write_text(json.dumps(manifest, ensure_ascii=False, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
