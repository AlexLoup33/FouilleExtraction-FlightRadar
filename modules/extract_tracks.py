"""Étape 2 : trajectoires pour la vue radar (site/tracks/YYYY-MM.json). Parsing parallèle (multiprocessing).
Un avion = suite de positions consécutives (trous <= MAX_GAP comblés par interpolation).
La trajectoire est coupée si le trou est trop long, si l'indicatif change (nouveau vol) ou si le saut est impossible."""
import json, math
from multiprocessing import Pool
from pathlib import Path

from .common import DATA, MAX_SEEN_POS, SITE, in_air, load, progress, snapshot_files

MAX_GAP = 1800                         # s : au-delà, on ne relie plus deux positions
MAX_KT = 1000                          # vitesse apparente max entre deux relevés

R = lambda x: round(x, 3)


def _turn(a, b, w):
    """Interpolation d'angle par le plus court chemin (350° -> 10° passe par 0°)."""
    return a + ((b - a + 180) % 360 - 180) * w


def _jump(p, q, dt):
    """True si aller de p à q en dt secondes est impossible (marge : âge maximal d'une position)."""
    la1, la2 = math.radians(p[0]), math.radians(q[0])
    h = math.sin((la2 - la1) / 2) ** 2 + math.cos(la1) * math.cos(la2) * math.sin(math.radians(q[1] - p[1]) / 2) ** 2
    return 6880 * math.asin(min(1, math.sqrt(h))) > MAX_KT * (dt + MAX_SEEN_POS) / 3600   # milles nautiques


def _parse(path):
    try:
        return _records(load(path))
    except Exception as e:
        print("\nfichier ignoré", path, e)
        return None


def _records(d):
    return round(d["now"], 1), [(a["hex"], a["lat"], a["lon"], a["alt_baro"], a.get("track", 0), a.get("gs", 0),
                                 (a.get("flight") or "").strip(), a.get("t") or "", a.get("r") or "")
                                for a in d["aircraft"] if in_air(a)]


def _pack(h, m, fl, seg, pts):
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
            p = [pts[a][k] + (pts[b][k] - pts[a][k]) * w for k in range(5)]
            p[1] = (_turn(pts[a][1], pts[b][1], w) + 180) % 360 - 180      # longitude : passage du 180e méridien
            p[3] = _turn(pts[a][3], pts[b][3], w) % 360                    # cap : passage par le nord
        flat += [R(p[0]), R(p[1]), int(p[2]), int(p[3]), int(p[4])]
    return [[h, fl, m[0], m[1], seg[0], flat]]


def build_month(results):
    ts, pts, meta = [], {}, {}
    for i, (now, recs) in enumerate(results):
        ts.append(now)
        for h, la, lo, alt, trk, gs, fl, t, r in recs:
            pts.setdefault(h, {})[i] = (la, lo, alt, trk, gs, fl)
            m = meta.setdefault(h, ["", ""])
            m[0] = t or m[0]; m[1] = r or m[1]
    steps = sorted(b - a for a, b in zip(ts, ts[1:]))
    gap = max(MAX_GAP, 1.2 * steps[len(steps) // 2]) if steps else MAX_GAP     # grand pas (--stride) : relie au moins les voisins
    out = []
    for h, p in pts.items():
        seg, cur = [], ""
        for i in sorted(p):
            fl = p[i][5]
            if seg:
                dt = ts[i] - ts[seg[-1]]
                if dt > gap or (fl and cur and fl != cur) or _jump(p[seg[-1]], p[i], dt):
                    out += _pack(h, meta[h], cur, seg, p); seg, cur = [], ""
            seg.append(i); cur = fl or cur
        if seg:
            out += _pack(h, meta[h], cur, seg, p)
    return {"ts": ts, "ac": out}


def run(root=DATA, out=SITE / "tracks", workers=None, day=1, stride=1, only=None):
    out = Path(out); out.mkdir(parents=True, exist_ok=True)
    with Pool(workers) as p:
        for key, files in snapshot_files(Path(root), day, only).items():
            files = files[::stride]
            res = list(progress(p.imap(_parse, map(str, files), chunksize=4), len(files), key, every=50))
            t = build_month([r for r in res if r])
            (out / f"{key}.json").write_text(json.dumps(t, separators=(",", ":")))
            print(key, len(t["ts"]), "snapshots,", len(t["ac"]), "trajectoires")
    (out / "index.json").write_text(json.dumps(sorted(p.stem for p in out.glob("20*.json"))))
