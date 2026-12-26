"""Prépare presentation/donnees.json à partir de data/stats.csv, site/data.js et site/countries.js.
Usage : python presentation/extraire.py   (bibliothèque standard seulement)"""
import csv, json
from collections import defaultdict
from datetime import date
from pathlib import Path

ICI = Path(__file__).resolve().parent
ROOT = ICI.parent
TOUS = "Tous les avions"

D, mois = defaultdict(dict), set()
with open(ROOT / "data" / "stats.csv", encoding="utf-8", newline="") as f:
    for r in csv.DictReader(f):
        mois.add(r["mois"])
        D[r["region"], r["critere"], r["valeur"]][r["mois"]] = float(r["avions_moyens"])
MOIS = sorted(mois)


def serie(region, critere, valeurs, debut, fin):
    """Somme des valeurs demandées, mois par mois. Une absence dans le CSV vaut zéro."""
    valeurs = [valeurs] if isinstance(valeurs, str) else valeurs
    return [round(sum(D[region, critere, v].get(m, 0) for v in valeurs), 3) for m in MOIS if debut <= m <= fin]


def total(region, debut, fin):
    return serie(region, "total", TOUS, debut, fin)


def periode(debut, fin):
    return [m for m in MOIS if debut <= m <= fin]


def js(nom):
    t = (ROOT / "site" / nom).read_text(encoding="utf-8")
    return json.loads(t[t.index("{"):].rstrip().rstrip(";"))


# --- Covid
covid = {"mois": periode("2019-01", "2022-12")}
for cle, reg in (("europe", "Europe"), ("amerique", "Amérique du Nord")):
    v = total(reg, "2019-01", "2022-12")
    base = v[covid["mois"].index("2019-04")]
    covid[cle] = [round(100 * x / base, 3) for x in v]

types = [("Airbus A320", "A320"), ("Boeing 737-800", "B738"), ("Airbus A319", "A319"),
         ("Boeing 767-300", "B763"), ("Piper PA-28", "P28A"), ("Cessna 172", "C172")]
covid_types = [[nom, D["Monde", "type", t]["2019-04"], D["Monde", "type", t]["2020-04"]] for nom, t in types]
basse = [100 * D["Monde", "altitude", "< 10 000 ft"][m] / D["Monde", "total", TOUS][m] for m in ("2019-04", "2020-04")]

# --- Ukraine et Russie
EUROPE = ["AFR", "BAW", "DLH", "FIN", "KLM", "SAS", "LOT", "VIR"]
JAPON_COREE = ["JAL", "ANA", "KAL", "AAR"]
CHINE = ["CCA", "CES", "CSN", "CHH", "CSC"]
russie = {"mois": periode("2021-01", "2023-12")}
for cle, liste in (("europe", EUROPE), ("japon_coree", JAPON_COREE), ("chine", CHINE)):
    russie[cle] = serie("Russie", "compagnie", liste, "2021-01", "2023-12")

# --- Moyen-Orient : série, compagnies et cartes avant / pendant
golfe = [("Emirates", "UAE"), ("Qatar Airways", "QTR"), ("Etihad", "ETD"), ("flydubai", "FDB"), ("Turkish Airlines", "THY")]
densite = js("data.js")
LAT, LON = (12, 42), (32, 64)


def cellules(m):
    return [[-180 + lo * 2, -90 + la * 2, n] for la, lo, n in densite["months"][m]["cells"]
            if LAT[0] <= -90 + la * 2 < LAT[1] and LON[0] <= -180 + lo * 2 < LON[1]]


def frontieres():
    """Arcs TopoJSON décodés, réduits aux segments situés dans le cadre."""
    t = js("countries.js")
    (sx, sy), (tx, ty) = t["transform"]["scale"], t["transform"]["translate"]
    lignes = []
    for arc in t["arcs"]:
        x = y = 0
        cours = []
        for dx, dy in arc:
            x += dx; y += dy
            p = [round(x * sx + tx, 2), round(y * sy + ty, 2)]
            if LON[0] <= p[0] <= LON[1] and LAT[0] <= p[1] <= LAT[1]:
                cours.append(p)
            else:
                if len(cours) > 1:
                    lignes.append(cours)
                cours = []
        if len(cours) > 1:
            lignes.append(cours)
    return lignes


# --- 737 MAX et renouvellement des flottes (A319/A320/A321 et 737 : ancienne et nouvelle génération)
def part_neuve(neufs, anciens):
    n = serie("Monde", "type", neufs, "2016-07", "2026-12")
    a = serie("Monde", "type", anciens, "2016-07", "2026-12")
    return [round(100 * x / (x + y), 1) if x + y else 0 for x, y in zip(n, a)]


flotte = {"mois": MOIS,
          "airbus": part_neuve(["A19N", "A20N", "A21N"], ["A319", "A320", "A321"]),
          "boeing": part_neuve(["B37M", "B38M", "B39M"], ["B736", "B737", "B738", "B739"])}

# --- Effet du jour de la semaine : FedEx, 2024-2026
jours = defaultdict(list)
for m in periode("2024-01", "2026-12"):
    jours[date.fromisoformat(m + "-01").weekday()].append(D["Monde", "compagnie", "FDX"].get(m, 0))
fedex = [[n, round(sum(jours[i]) / len(jours[i]), 1), len(jours[i])]
         for i, n in enumerate(["lun.", "mar.", "mer.", "jeu.", "ven.", "sam.", "dim."])]

# --- Décembre 2026
def heures(m):
    return [round(D["Europe", "heure", f"{h:02d} h"].get(m, 0)) for h in range(24)]


dec = [[nom, D["Monde", "compagnie", c]["2025-12"], D["Monde", "compagnie", c]["2026-12"]]
       for nom, c in (("Ryanair", "RYR"), ("Eurowings", "EWG"), ("easyJet", "EZY"), ("Vueling", "VLG"),
                      ("Lufthansa", "DLH"), ("British Airways", "BAW"), ("Iberia", "IBE"))]

out = {
    "nb_mois": len(MOIS),
    "couverture": [[-180 + lo * 2, -90 + la * 2, n] for la, lo, n in densite["months"]["2026-10"]["cells"] if n >= 0.05],
    "covid": covid, "covid_types": covid_types, "basse": basse,
    "ukraine": {"mois": periode("2021-01", "2023-12"), "v": total("Ukraine (centre)", "2021-01", "2023-12")},
    "russie": russie,
    "orient": {"mois": periode("2025-01", "2026-12"), "v": total("Moyen-Orient", "2025-01", "2026-12"),
               "cies": [[n, *serie("Moyen-Orient", "compagnie", c, "2026-02", "2026-03")] for n, c in golfe],
               "avant": cellules("2026-02"), "pendant": cellules("2026-03"), "frontieres": frontieres()},
    "max": {"mois": periode("2018-01", "2022-12"),
            "v": serie("Monde", "type", ["B37M", "B38M", "B39M"], "2018-01", "2022-12")},
    "flotte": flotte, "fedex": fedex,
    "dec": {"h2025": heures("2025-12"), "h2026": heures("2026-12"), "cies": dec},
}
(ICI / "donnees.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")

if __name__ == "__main__":
    ap = lambda v: f"{v[0]:.1f} -> {v[1]:.1f} ({100 * (v[1] / v[0] - 1):.0f} %)"
    c = covid["mois"].index("2020-04")
    print("Covid, avril 2020 (avril 2019 = 100) :", covid["europe"][c], covid["amerique"][c])
    for n, *v in covid_types: print(" ", n, ap(v))
    print("Part sous 10 000 ft :", basse)
    print("Russie :", *zip(russie["mois"][11:17], russie["europe"][11:17], russie["japon_coree"][11:17], russie["chine"][11:17]), sep="\n  ")
    print("Moyen-Orient :", out["orient"]["v"], out["orient"]["cies"])
    print("737 MAX :", list(zip(out["max"]["mois"], out["max"]["v"]))[12:40])
    print("Flotte :", [(m, a, b) for m, a, b in zip(MOIS, flotte["airbus"], flotte["boeing"]) if m[5:] in ("06", "12")][-8:])
    print("FedEx :", fedex)
    print("Décembre :", [(n, ap(v)) for n, *v in dec])
