"""Étape 1 : snapshots -> grilles de densité mensuelles (site/data.js). Parallèle sur les FICHIERS (multiprocessing)."""
import json
from collections import Counter, defaultdict
from multiprocessing import Pool
from pathlib import Path

from .common import CELL, DATA, SITE, in_air, load, progress, snapshot_files


def _existing(out):
    """Mois déjà présents dans data.js : --only complète le fichier au lieu de l'écraser."""
    out = Path(out)
    if not out.exists():
        return {}
    d = json.loads(out.read_text().removeprefix("const DATA=").rstrip().removesuffix(";"))
    if d["cell"] != CELL:
        raise SystemExit(f"{out} utilise des cellules de {d['cell']}° (CELL={CELL}) : relance `grid` sans --only")
    return d["months"]


def _worker(args):
    key, path = args
    try:
        ac = [a for a in load(path)["aircraft"] if in_air(a)]
    except Exception as e:
        print("\nfichier ignoré", path, e)
        return key, None, None
    cells = Counter((int((a["lat"] + 90) // CELL), int((a["lon"] + 180) // CELL)) for a in ac)
    return key, len(ac), cells


def run(root=DATA, out=SITE / "data.js", workers=None, day=1, only=None):
    months = _existing(out) if only else {}
    files = snapshot_files(Path(root), day, only)
    jobs = [(k, str(f)) for k, fs in files.items() for f in fs]
    agg = defaultdict(lambda: {"n": [], "cells": Counter()})
    with Pool(workers) as p:
        for key, n, cells in progress(p.imap_unordered(_worker, jobs, chunksize=8), len(jobs), "grille"):
            if n is not None:
                agg[key]["n"].append(n)
                agg[key]["cells"].update(cells)
    hours = {k: len({f.name[:2] for f in fs}) for k, fs in files.items()}   # heures UTC couvertes (24 = journée complète)
    for key in sorted(agg):
        k = len(agg[key]["n"])
        months[key] = {"n": round(sum(agg[key]["n"]) / k), "snaps": k, "hours": hours[key],
                       "cells": [[i, j, round(c / k, 2)] for (i, j), c in agg[key]["cells"].items()]}
    months = dict(sorted(months.items()))
    Path(out).write_text("const DATA=" + json.dumps({"cell": CELL, "months": months}, separators=(",", ":")) + ";")
    print(len(months), "mois ->", out)
