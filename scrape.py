#!/usr/bin/env python3
"""Hämtar Skurubrons månadsstatistik från Transportstyrelsen och skriver data.json.

Bara standardbiblioteket används, inga pip-installationer behövs.
Kör: python scrape.py
"""
import json
import re
import sys
import urllib.request
from datetime import datetime, timezone
from html.parser import HTMLParser

BASE = ("https://www.transportstyrelsen.se/sv/om-oss/statistik-och-analys/"
        "statistik-inom-vagtrafik/infrastrukturavgift-statistik/skurubron/")
FEE_SEK = 4  # kr per passage (kontrollera om avgiften någon gång ändras)
FIRST_YEAR = 2023  # avgiften infördes 1 oktober 2023
MONTHS = ["januari", "februari", "mars", "april", "maj", "juni", "juli",
          "augusti", "september", "oktober", "november", "december"]


def page_urls(year_now):
    """Innevarande år ligger på huvudsidan, tidigare år på /statistik-ÅÅÅÅ/."""
    urls = {year_now: BASE}
    for y in range(FIRST_YEAR, year_now):
        urls[y] = f"{BASE}statistik-{y}/"
    return urls


class TableParser(HTMLParser):
    """Plockar ut alla tabeller som listor av rader med cell-text."""

    def __init__(self):
        super().__init__()
        self.tables, self._table, self._row, self._cell = [], None, None, None

    def handle_starttag(self, tag, attrs):
        if tag == "table":
            self._table = []
        elif tag == "tr" and self._table is not None:
            self._row = []
        elif tag in ("td", "th") and self._row is not None:
            self._cell = []

    def handle_data(self, data):
        if self._cell is not None:
            self._cell.append(data)

    def handle_endtag(self, tag):
        if tag in ("td", "th") and self._cell is not None:
            self._row.append(" ".join("".join(self._cell).split()))
            self._cell = None
        elif tag == "tr" and self._row is not None:
            if self._row:
                self._table.append(self._row)
            self._row = None
        elif tag == "table" and self._table is not None:
            self.tables.append(self._table)
            self._table = None


def to_int(text):
    """'1 436 900' -> 1436900. Tomt eller ogiltigt -> None."""
    digits = re.sub(r"[^\d]", "", text or "")
    return int(digits) if digits else None


def month_number(name):
    name = (name or "").strip().lower()
    return MONTHS.index(name) + 1 if name in MONTHS else None


def parse_year(html, year):
    """Returnerar {månadsnummer: {...}} för ett år."""
    p = TableParser()
    p.feed(html)
    out = {}
    beslut_tables = 0
    for table in p.tables:
        header = " ".join(table[0]).lower()
        if "totalt antal passager" in header:
            for row in table[1:]:
                m = month_number(row[0])
                if m and len(row) >= 4:
                    d = out.setdefault(m, {})
                    d["total_passages"] = to_int(row[1])
                    d["chargeable_passages"] = to_int(row[3])
        elif "belopp avgiftsbeslut" in header:
            # Första tabellen = svenska fordon, andra = utländska fordon
            key = "belopp_swedish" if beslut_tables == 0 else "belopp_foreign"
            beslut_tables += 1
            for row in table[1:]:
                m = month_number(row[0])
                if m and len(row) >= 3:
                    out.setdefault(m, {})[key] = to_int(row[2])
    return out


def fetch(url):
    req = urllib.request.Request(url, headers={
        "User-Agent": "skurubron-statistik-privat-projekt (månadsvis hämtning)"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read().decode("utf-8", errors="replace")


def detect_year(html):
    """Läser årtalet ur rubriken 'Antal passager per månad ÅÅÅÅ'. None om det saknas."""
    m = re.search(r"Antal passager per m[åa]nad\s+(20\d{2})", html)
    return int(m.group(1)) if m else None


def build(year_now=None, fetcher=fetch):
    year_now = year_now or datetime.now().year
    found = {}  # (år, månad) -> rad; dubbletter skrivs över
    for year, url in sorted(page_urls(year_now).items()):
        try:
            html = fetcher(url)
        except Exception as e:  # ett fel på ett år ska inte fälla allt
            print(f"Varning: kunde inte hämta {year}: {e}", file=sys.stderr)
            continue
        # Huvudsidan kan i början av januari fortfarande visa förra året.
        # Därför går sidans egen rubrik före vår gissning.
        page_year = detect_year(html) or year
        if page_year != year:
            print(f"Info: sidan för {year} visar {page_year}, använder {page_year}",
                  file=sys.stderr)
        for m, d in sorted(parse_year(html, page_year).items()):
            if d.get("chargeable_passages") is None:
                continue  # månaden är inte publicerad än
            if (page_year, m) < (2023, 10):
                continue  # före avgiftens start
            d.update(year=page_year, month=m,
                     revenue_est=d["chargeable_passages"] * FEE_SEK)
            found[(page_year, m)] = d
    rows = [found[k] for k in sorted(found)]
    return {
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "fee_sek": FEE_SEK,
        "source": BASE,
        "months": rows,
    }


if __name__ == "__main__":
    result = build()
    if not result["months"]:
        sys.exit("Ingen data hittades, skriver inte över data.json")
    try:
        with open("data.json", encoding="utf-8") as f:
            old_n = len(json.load(f).get("months", []))
    except (OSError, ValueError):
        old_n = 0
    if len(result["months"]) < old_n:
        sys.exit(f"Hittade bara {len(result['months'])} månader mot tidigare {old_n}, "
                 "skriver inte över data.json (sidstrukturen kan ha ändrats)")
    with open("data.json", "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=1)
    print(f"Skrev {len(result['months'])} månader till data.json")
