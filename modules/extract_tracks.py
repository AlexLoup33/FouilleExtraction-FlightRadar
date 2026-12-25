"""Étape 2 : trajectoires pour la vue radar (site/tracks/YYYY-MM.json). Parsing parallèle (multiprocessing).
Un avion = suite de positions consécutives (trous <= 2 snapshots comblés par interpolation)."""
import json
from multiprocessing import Pool
from pathlib import Path

from .common import DATA, SITE, in_air, load, progress, snapshot_files

R = lambda x: round(x, 3)


def _parse(path):
    d = load(path)
    return round(d["now"], 1), [(a["hex"], a["lat"], a["lon"], a["alt_baro"], a.get("track", 0), a.get("gs", 0),
                                 (a.get("flight") or "").strip(), a.get("t") or "", a.get("r") or "")
                                for a in d["aircraft"] if in_air(a)]


def _pack(h, m, seg, pts):
    if len(seg) < 2:
        return []
    la, lo = [pts[i][0] for i in seg], [pts[i][1] for i in seg]
    if len(seg) >= 3 and max(la) - min(la) < 0.03 and max(lo) - min(lo) < 0.03:
        return []                                       # quasi immobile (~3 km) sur toute la fenêtre : au sol / donnée figée
    flat = []
    for i in range(seg[0], seg[-1] + 1):
        if i in pts:
            p = pts[i]
        else:                                           # interpolation linéaire sur le trou
            a = max(j for j in seg if j < i); b = min(j for j in seg if j > i); w = (i - a) / (b - a)
            p = tuple(pts[a][k] + (pts[b][k] - pts[a][k]) * w for k in range(5))
        flat += [R(p[0]), R(p[1]), int(p[2]), int(p[3]), int(p[4])]
    return [[h, m[0], m[1], m[2], seg[0], flat]]


def build_month(results):
    ts, pts, meta = [], {}, {}
    for i, (now, recs) in enumerate(results):
        ts.append(now)
        for h, la, lo, alt, trk, gs, fl, t, r in recs:
            pts.setdefault(h, {})[i] = (la, lo, alt, trk, gs)
            m = meta.setdefault(h, ["", "", ""])
            m[0] = fl or m[0]; m[1] = t or m[1]; m[2] = r or m[2]
    out = []
    for h, p in pts.items():
        seg = []
        for i in sorted(p):
            if seg and i - seg[-1] > 3:
                out += _pack(h, meta[h], seg, p); seg = []
            seg.append(i)
        if seg:
            out += _pack(h, meta[h], seg, p)
    return {"ts": ts, "ac": out}


def run(root=DATA, out=SITE / "tracks", workers=None, day=1, stride=1, only=None):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    with Pool(workers) as p:
        for key, files in snapshot_files(Path(root), day, only).items():
            files = files[::stride]
            res = list(progress(p.imap(_parse, map(str, files), chunksize=4), len(files), key, every=50))
            t = build_month(res)
            (out / f"{key}.json").write_text(json.dumps(t, separators=(",", ":")))
            print(key, len(t["ts"]), "snapshots,", len(t["ac"]), "trajectoires")
    (out / "index.json").write_text(json.dumps(sorted(p.stem for p in out.glob("20*.json"))))
