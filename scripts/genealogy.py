#!/usr/bin/env python3
"""Liest den Gramps-Export (original/genealogy/) und schreibt src/data/stammbaum.json.

Privacy-Regeln:
- oeffentlich: Sterbedatum vorhanden, ODER Geburtsjahr <= 1915 (110-Jahre-Regel),
  ODER Generation >= 2 im Stammbaum (Grosseltern und aelter -> nachweislich vor 1930 geboren,
  heute niemand mehr am Leben)
- Frank selbst: Name ja (er hat hier ein Profil), Datum nein
- NAME_ONLY: lebende Personen, deren Namen Frank freigegeben hat (nur Name, keine Daten)
- alle uebrigen: "privat" (Name, Daten, Orte werden nicht ausgegeben)
- Adressen, Telefon, Quellen, Notizen: werden nie uebernommen

Aufruf:  python3 scripts/genealogy.py
"""
import collections
import json
import re
from pathlib import Path

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "original/genealogy/ppl"
OUT = ROOT / "src/data/stammbaum.json"

SELF = "I0000"  # Frank Pfabigan
# Freigaben, die Franks Zustimmung brauchen (hier nur, falls spaeter noetig)
PUBLIC_EXTRA: set[str] = set()
SEALED: set[str] = set()  # niemals namentlich nennen, auch wenn tot
# Lebende Personen, deren Namen freigegeben sind (Frank: "Mutter und Schwester nennen") -> nur Name, keine Daten
NAME_ONLY: set[str] = {"I0001", "I0002"}  # Sandra Pfabigan, Helga Heidelore Pfabigan


def clean(s: str) -> str:
    return re.sub(r"\s+", " ", s.replace("\xa0", " ")).strip()


def parse(path: Path) -> dict:
    soup = BeautifulSoup(path.read_text(encoding="utf-8"), "lxml")
    c = soup.select_one("#IndividualDetail")
    gid = gender = ""
    for tr in c.select(".infolist tr"):
        tds = tr.find_all("td")
        if len(tds) >= 2 and tds[0].get("class") == ["ColumnAttribute"]:
            key = clean(tds[0].get_text())
            if key == "Gramps-ID":
                gid = clean(tds[1].get_text())
            elif key == "Geschlecht":
                gender = clean(tds[1].get_text())

    name = clean(c.find("h3").get_text())
    fam, _, given = name.partition(", ")
    birth_name = ""
    for tr in c.select(".infolist tr"):
        tds = tr.find_all("td")
        if len(tds) >= 2 and clean(tds[0].get_text()) == "Geburtsname":
            birth_name = clean(tds[1].get_text())
            break

    ev = {}
    for tr in c.select("table.eventlist tr"):
        tds = tr.find_all("td")
        if len(tds) >= 2:
            k = clean(tds[0].get_text())
            if k in ("Geburt", "Tod") and k not in ev:
                ev[k] = {
                    "date": clean(tds[1].get_text()),
                    "place": clean(tds[2].get_text()) if len(tds) > 2 else "",
                }

    parents = {}
    pt = c.select_one("#parents")
    if pt:
        for tr in pt.select("tr"):
            tds = tr.find_all("td")
            if len(tds) >= 2:
                rel = clean(tds[0].get_text())
                a = tr.find("a")
                if rel in ("Vater", "Mutter") and a:
                    m = re.search(r"\[(I\d+)\]", a.get_text())
                    if m:
                        parents[rel] = m.group(1)

    return {
        "id": gid,
        "given": given,
        "family": fam,
        "birthName": birth_name,
        "gender": gender,
        "birth": ev.get("Geburt", {}),
        "death": ev.get("Tod", {}),
        "parents": parents,
    }


def year(date: str) -> int | None:
    m = re.search(r"(\d{4})", date or "")
    return int(m.group(1)) if m else None


def main() -> None:
    persons = [p for p in (parse(p) for p in sorted(SRC.rglob("*.html"))) if p["id"]]
    by_id = {p["id"]: p for p in persons}

    kids = collections.defaultdict(list)
    for p in persons:
        for par in p["parents"].values():
            kids[par].append(p["id"])

    # Generation relativ zu Frank: 0 er selbst, 1 Eltern/Geschwister, 2 Grosseltern ...
    gen: dict[str, int] = {SELF: 0}
    q = collections.deque([SELF])
    while q:
        x = q.popleft()
        for par in by_id.get(x, {}).get("parents", {}).values():
            if par not in gen and par in by_id:
                gen[par] = gen[x] + 1
                q.append(par)
        for k in kids[x]:
            if k not in gen:
                gen[k] = gen[x] - 1
                q.append(k)

    def is_public(p: dict) -> bool:
        if p["id"] in SEALED:
            return False
        if p["id"] in PUBLIC_EXTRA:
            return True
        if p["death"].get("date"):
            return True
        y = year(p["birth"].get("date", ""))
        if y is not None and y <= 1915:
            return True
        g = gen.get(p["id"])
        return g is not None and g >= 2

    out = []
    for p in persons:
        e = {"id": p["id"], "gen": gen.get(p["id"]), "parents": p["parents"]}
        if p["id"] == SELF:
            e.update({"given": p["given"], "family": p["family"], "self": True, "living": True})
        elif p["id"] in NAME_ONLY:
            e.update({"given": p["given"], "family": p["family"], "living": True})
            bf, _, _ = p.get("birthName", "").partition(", ")
            if bf and bf != p["family"]:
                e["birthFamily"] = bf
        elif is_public(p):
            e.update(
                {
                    "given": p["given"],
                    "family": p["family"],
                    "birth": p["birth"].get("date", ""),
                    "death": p["death"].get("date", ""),
                    "birthPlace": p["birth"].get("place", ""),
                    "deathPlace": p["death"].get("place", ""),
                    "living": False,
                }
            )
        else:
            e.update({"privat": True, "living": True})
        out.append(e)

    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(
        json.dumps({"stand": "2024-01-26", "quelle": "Gramps 5.1.6", "persons": out},
                   ensure_ascii=False, indent=1),
        encoding="utf-8",
    )
    public = sum(1 for e in out if not e.get("privat"))
    print(f"geschrieben {OUT}: {len(out)} Personen, davon oeffentlich {public}")


if __name__ == "__main__":
    main()
