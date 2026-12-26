"""Étape 3 : statistiques par mois et par région -> data/stats.csv (complet) et site/stats-data.js (page stats.html).
Mesure : nombre moyen d'avions en vol au même instant (moyenne par heure UTC, puis moyenne des heures).
Un mois = un processus. Pour ajouter une région ou un critère : REGIONS et _dims ci-dessous."""
import csv, gc, json, re
from collections import Counter, defaultdict
from functools import lru_cache
from multiprocessing import Pool
from pathlib import Path

from .common import DATA, ROOT, SITE, in_air, load, progress, snapshot_files

# Rectangles (lat min, lat max, lon min, lon max), en degrés ENTIERS. Ils peuvent se chevaucher.
REGIONS = {
    "Monde": (-90, 90, -180, 180),
    "Europe": (35, 71, -11, 32),
    "France et abords": (42, 51, -5, 8),
    "Ukraine (centre)": (47, 51, 30, 36),   # entièrement dans le pays : un rectangle plus large capte les voisins
    "Russie": (50, 78, 38, 180),
    "Moyen-Orient": (12, 42, 32, 63),
    "Afrique": (-35, 37, -18, 52),
    "Asie du Sud": (5, 36, 61, 98),
    "Asie de l’Est": (18, 54, 100, 146),
    "Océanie": (-48, -10, 110, 180),
    "Amérique du Nord": (15, 72, -170, -52),
    "Amérique du Sud": (-56, 13, -82, -34),
}
TOP = 40                               # valeurs gardées dans la page par région et critère (le CSV contient tout)
UNKNOWN = "Inconnu"
AIRLINE = re.compile(r"[A-Z]{3}\d")    # indicatif de compagnie : AFR1234 -> AFR


@lru_cache(maxsize=None)
def _regions(la, lo):
    return tuple(n for n, (a, b, c, d) in REGIONS.items() if a <= la < b and c <= lo < d)


def _altitude(ft):
    return "< 10 000 ft" if ft < 10000 else "10 000 – 30 000 ft" if ft < 30000 else "≥ 30 000 ft"


def _dims(a):
    """Critères d'analyse d'un avion (le type est traité à part, car il manque dans certains mois)."""
    fl = (a.get("flight") or "").strip()
    return (("total", "Tous les avions"),
            ("compagnie", fl[:3] if AIRLINE.match(fl) else "Autre / privé"),
            ("altitude", _altitude(a["alt_baro"])))


def _month(args):
    """-> clé, heures couvertes, {(région, critère, valeur): moyenne}, {(région, hex): moyenne} sans type, {hex: type}"""
    key, files = args
    n, count, notype, types = Counter(), defaultdict(Counter), defaultdict(Counter), {}
    for f in files:
        try:
            ac = [a for a in load(f)["aircraft"] if in_air(a)]
        except Exception as e:
            print("\nfichier ignoré", f, e)
            continue
        h = Path(f).name[:2]
        n[h] += 1
        for a in ac:
            regs = _regions(min(int(a["lat"] // 1), 89), min(int(a["lon"] // 1), 179))
            t = a.get("t")
            if t:
                types[a["hex"]] = t
            else:
                notype[h][regs, a["hex"]] += 1
            count[h][regs, _dims(a), t] += 1
    mean, unk = Counter(), Counter()
    for h, c in count.items():
        w = 1 / (n[h] * len(n))
        for (regs, dims, t), k in c.items():
            for r in regs:
                for d, v in dims:
                    mean[r, d, v] += k * w
                if t:
                    mean[r, "type", t] += k * w
                mean[r, "heure", f"{h} h"] += k / n[h]             # moyenne de l'heure, pas de la journée
        for (regs, hx), k in notype[h].items():
            for r in regs:
                unk[r, hx] += k * w
    return key, len(n), mean, unk, types


def run(root=DATA, csv_out=ROOT / "data" / "stats.csv", js_out=SITE / "stats-data.js", workers=None):
    jobs = [(k, [str(f) for f in fs]) for k, fs in snapshot_files(Path(root)).items()]
    if not jobs:
        raise SystemExit(f"aucun snapshot dans {root}")
    with Pool(workers, initializer=gc.disable) as p:       # pas de cycles à ramasser : ~15 % plus rapide
        res = sorted(progress(p.imap_unordered(_month, jobs), len(jobs), "stats", every=1), key=lambda r: r[0])
    types = {}
    for *_, t in res:
        types.update(t)                # hex -> dernier type connu, tous mois confondus
    months = [r[0] for r in res]
    data = defaultdict(lambda: [0.0] * len(months))
    for i, (_, _, mean, unk, _) in enumerate(res):
        for k, v in mean.items():
            data[k][i] += v
        for (r, hx), v in unk.items():
            data[r, "type", types.get(hx, UNKNOWN)][i] += v
    keys = sorted(data)

    csv_out = Path(csv_out); csv_out.parent.mkdir(parents=True, exist_ok=True)
    with open(csv_out, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["mois", "heures_couvertes", "region", "critere", "valeur", "avions_moyens", "part_pct"])
        for r, d, v in keys:
            tot = data[r, "total", "Tous les avions"]
            for i, x in enumerate(data[r, d, v]):
                if x:
                    w.writerow([months[i], res[i][1], r, d, v, round(x, 3), "" if d == "heure" else round(100 * x / tot[i], 3)])

    # Une valeur du top d'une région est gardée dans TOUTES : une absence dans la page veut donc dire zéro.
    peak = defaultdict(list)
    for r, d, v in keys:
        peak[r, d].append((max(data[r, d, v]), v))
    keep = {(d, v) for (_, d), vs in peak.items() for _, v in sorted(vs, reverse=True)[:TOP]}
    out = {r: {} for r in REGIONS}
    for r, d, v in keys:
        if (d, v) in keep:
            out[r].setdefault(d, {})[v] = [round(x, 2) for x in data[r, d, v]]
    js = {"months": months, "hours": [r[1] for r in res], "regions": REGIONS, "data": out}
    Path(js_out).write_text("const STATS=" + json.dumps(js, ensure_ascii=False, separators=(",", ":")) + ";", encoding="utf-8")
    print(len(months), "mois ->", csv_out, "et", js_out)
