"""Fetch component files from the archive, one at a time, verified.

    python3 tools/fetch_components.py --family coloros --limit 4
    python3 tools/fetch_components.py --component "Hans freezer" --all
    python3 tools/fetch_components.py --max-size 100000

Every download is checked against the git blob SHA-1 the archive reports in its
`ETag`, so a truncated transfer is reported, never saved. The archive cuts
responses short (measured: ~24 KB on the plain view, ~11-24 KB on a
git-upload-pack POST, from every client and through third-party proxies), so
anything larger than that will come back as `truncated at N of M`; re-running
from a network that is not cut is what makes the big jars and apks obtainable.
"""
import sys, os, json, csv, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import extract

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
CSV = os.path.join(ROOT, "csv", "all-oems.csv")
MANIFEST = os.path.join(ROOT, "files", "manifest.jsonl")


def rows():
    with open(CSV) as fh:
        return list(csv.DictReader(fh))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--family")
    ap.add_argument("--component")
    ap.add_argument("--max-size", type=int, default=0,
                    help="skip files larger than this (0 = no limit)")
    ap.add_argument("--limit", type=int, default=0,
                    help="stop after this many successful saves")
    ap.add_argument("--attempts", type=int, default=1,
                    help="how many rows to try per component")
    ap.add_argument("--all", action="store_true", help="every row")
    a = ap.parse_args()

    rs = rows()
    if a.family:
        rs = [r for r in rs if r["family"] == a.family]
    if a.component:
        rs = [r for r in rs if a.component.lower() in r["component"].lower()]
    if not a.all:
        # one smallest row per (family, component) unless --all
        best = {}
        for r in rs:
            if not r["size_bytes"].isdigit():
                continue
            k = (r["family"], r["component"])
            sz = int(r["size_bytes"])
            if k not in best or sz < int(best[k]["size_bytes"]):
                best[k] = r
        rs = list(best.values())

    saved = truncated = 0
    for r in sorted(rs, key=lambda r: int(r["size_bytes"] or 0)):
        size = int(r["size_bytes"] or 0)
        if a.max_size and size > a.max_size:
            continue
        ok, info = extract.extract(r["vendor"], r["repo"], r["build_ref"], r["path"])
        info.update(family=r["family"], device=r["device"], tier=r["tier"],
                    android=r["android"], component=r["component"])
        extract.log(info)
        if ok:
            saved += 1
            print(f"OK   {r['family']:10} {info['size']:9} {r['path']}", flush=True)
            if a.limit and saved >= a.limit:
                break
        else:
            truncated += 1
            print(f"CUT  {r['family']:10} {size:9} {r['path']} — {info.get('reason')}",
                  flush=True)
    print(f"\n{saved} saved, {truncated} cut short. Files are under files/, "
          f"verified rows appended to {os.path.relpath(MANIFEST, ROOT)}.")
    if truncated:
        print("Re-run this on a connection the archive does not truncate to get "
              "those files: the same command, same paths.")


if __name__ == "__main__":
    main()
