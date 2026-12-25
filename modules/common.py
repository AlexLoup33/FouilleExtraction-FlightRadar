"""Utilitaires partagés : chemins, lecture des snapshots, filtre « avion en vol », progression."""
import gzip, json, sys, time
from pathlib import Path

try:                                   # orjson est optionnel
    import orjson
    _loads = orjson.loads
except ImportError:
    _loads = json.loads

ROOT = Path(__file__).resolve().parent.parent
DATA = ROOT / "data" / "readsb"
SITE = ROOT / "site"
MAX_SEEN_POS = 15                      # s : au-delà, la position est « périmée » (dernier relevé trop ancien)
CELL = 2.0                             # taille des cellules de la grille de densité (degrés)


def load(path) -> dict:
    """Lit un snapshot. Les anciens fichiers .json.gz de la v1 étaient du JSON brut : on gère les deux."""
    raw = Path(path).read_bytes()
    if raw[:2] == b"\x1f\x8b":
        raw = gzip.decompress(raw)
    return _loads(raw)


def in_air(a: dict) -> bool:
    """Position fraîche, valide et en vol (exclut positions périmées, "ground"/None, coordonnées et vitesses aberrantes)."""
    if "lat" not in a or "lon" not in a:
        return False
    if a.get("seen_pos", 0) > MAX_SEEN_POS:   # readsb garde la DERNIÈRE position connue : sans ce filtre, avions « fantômes » figés
        return False
    if not (-90 <= a["lat"] <= 90 and -180 <= a["lon"] <= 180):
        return False
    alt = a.get("alt_baro")
    if not isinstance(alt, (int, float)) or alt < 500:
        return False
    return a.get("gs", 0) < 1000       # gs=11308 observé : bruit


def snapshot_files(root: Path, day: int = 1, only=None):
    """{ 'YYYY-MM': [fichiers triés] } pour le jour `day` de chaque mois (filtrable via only={'2022-02',...})."""
    out = {}
    for d in sorted(root.glob(f"*/*/{day:02d}")):
        key = f"{d.parts[-3]}-{d.parts[-2]}"
        if only and key not in only:
            continue
        files = sorted(d.glob("*.json*"))
        if files:
            out[key] = files
    return out


def progress(iterable, total, label="", every=200):
    t0 = time.time()
    for i, x in enumerate(iterable, 1):
        if i % every == 0 or i == total:
            rate = i / (time.time() - t0 + 1e-9)
            print(f"\r{label} {i}/{total} ({rate:.0f}/s)", end="", file=sys.stderr, flush=True)
        yield x
    print(file=sys.stderr)
