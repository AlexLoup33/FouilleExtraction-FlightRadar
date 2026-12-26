#!/usr/bin/env python3
"""Point d'entrée du projet.
  python main.py scrape --years 2022 --months 1-3 --step 900          # télécharge
  python main.py scrape --years 2022 --months 2 --from 12:00 --to 13:00 --step 10   # fenêtre dense pour le radar
  python main.py grid                                                  # grilles de densité -> site/data.js
  python main.py tracks [--stride 1] [--only 2022-02,2022-03]          # trajectoires -> site/tracks/
  python main.py stats                                                 # statistiques -> data/stats.csv et page Analyses
  python main.py serve                                                 # http://localhost:8000
"""
import argparse, os, webbrowser
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer


def span(s):                      # "2017-2026" ou "1-3" ou "5" ou "1,4,7"
    out = []
    for part in s.split(","):
        a, _, b = part.partition("-")
        out += range(int(a), int(b or a) + 1)
    return out


def hms(s):
    h, m = s.split(":")[:2]
    return int(h) * 3600 + int(m) * 60


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    cpu = os.cpu_count() or 4
    s = sub.add_parser("scrape")
    s.add_argument("--years", default="2017-2026"); s.add_argument("--months", default="1-12")
    s.add_argument("--day", type=int, default=1); s.add_argument("--step", type=int, default=900, help="secondes entre snapshots")
    s.add_argument("--from", dest="t_from", default="00:00"); s.add_argument("--to", dest="t_to", default="24:00")
    s.add_argument("--workers", type=int, default=48, help="threads HTTP (baisse si le serveur te limite)")
    s.add_argument("--base", default=None)
    g = sub.add_parser("grid"); g.add_argument("--workers", type=int, default=cpu); g.add_argument("--only", default=""); g.add_argument("--root", default=None, help="dossier readsb (défaut data/readsb)")
    t = sub.add_parser("tracks"); t.add_argument("--workers", type=int, default=cpu)
    t.add_argument("--stride", type=int, default=1, help="garde 1 snapshot sur N"); t.add_argument("--only", default=""); t.add_argument("--root", default=None)
    st = sub.add_parser("stats"); st.add_argument("--workers", type=int, default=cpu); st.add_argument("--root", default=None)
    v = sub.add_parser("serve"); v.add_argument("--port", type=int, default=8000)
    v.add_argument("--host", default="127.0.0.1", help="0.0.0.0 pour ouvrir le site au réseau local")
    a = ap.parse_args()
    only = set(filter(None, getattr(a, "only", "").split(","))) or None

    if a.cmd == "scrape":
        from modules import scrapper
        scrapper.run(span(a.years), span(a.months), a.day, a.step, hms(a.t_from), hms(a.t_to), a.workers,
                     a.base or scrapper.BASE)
    elif a.cmd == "grid":
        from modules import extract; extract.run(root=a.root or extract.DATA, workers=a.workers, only=only)
    elif a.cmd == "tracks":
        from modules import extract_tracks; extract_tracks.run(root=a.root or extract_tracks.DATA, workers=a.workers, stride=a.stride, only=only)
    elif a.cmd == "stats":
        from modules import stats; stats.run(root=a.root or stats.DATA, workers=a.workers)
    elif a.cmd == "serve":
        from modules.common import SITE
        srv = ThreadingHTTPServer((a.host, a.port), partial(SimpleHTTPRequestHandler, directory=str(SITE)))
        print(f"http://localhost:{a.port}  (Ctrl+C pour arrêter)"); webbrowser.open(f"http://localhost:{a.port}")
        srv.serve_forever()
