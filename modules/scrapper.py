"""Téléchargement multi-thread des snapshots readsb-hist (ADS-B Exchange).
Téléchargement = I/O réseau -> threads (pas besoin de plusieurs processus).
Reprise automatique (fichiers déjà présents ignorés), écriture atomique, retries, 404 = fichier absent.
"""
import gzip, os, threading, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from itertools import product
from pathlib import Path

import requests
from .common import DATA, progress

BASE = "https://samples.adsbexchange.com/readsb-hist/"
_local = threading.local()


def _session():
    if not hasattr(_local, "s"):
        s = requests.Session()
        s.mount("https://", requests.adapters.HTTPAdapter(pool_connections=4, pool_maxsize=4))
        _local.s = s
    return _local.s


def targets(years, months, day, step, t_from, t_to):
    for y, m in product(years, months):
        for s in range(t_from, t_to, step):
            yield y, m, day, f"{s // 3600:02d}{s % 3600 // 60:02d}{s % 60:02d}Z.json.gz"


def fetch(t, base, root: Path, retries=3):
    y, m, d, name = t
    out = root / f"{y}/{m:02d}/{d:02d}" / name
    if out.exists() and out.stat().st_size > 0:
        return "skip"
    url = f"{base}{y}/{m:02d}/{d:02d}/{name}"
    for attempt in range(retries):
        try:
            r = _session().get(url, timeout=60)
            if r.status_code == 404:
                return "missing"
            r.raise_for_status()
            data = r.content          # requests a déjà décodé le Content-Encoding éventuel
            if data[:2] != b"\x1f\x8b":
                data = gzip.compress(data, 5)   # on stocke VRAIMENT en gzip (~6x plus petit)
            out.parent.mkdir(parents=True, exist_ok=True)
            tmp = out.with_suffix(f".tmp{threading.get_ident()}")
            tmp.write_bytes(data)
            os.replace(tmp, out)      # atomique : jamais de fichier à moitié écrit
            return "ok"
        except requests.RequestException:
            time.sleep(2 ** attempt)
    return "fail"


def run(years, months, day=1, step=900, t_from=0, t_to=86400, workers=48, base=BASE, root=DATA):
    tg = list(targets(years, months, day, step, t_from, t_to))
    stats = {"ok": 0, "skip": 0, "missing": 0, "fail": 0}
    print(f"{len(tg)} fichiers candidats, {workers} threads")
    with ThreadPoolExecutor(max_workers=workers) as ex:
        futs = [ex.submit(fetch, t, base, Path(root)) for t in tg]
        for f in progress(as_completed(futs), len(futs), "téléchargement"):
            stats[f.result()] += 1
    print(stats)
