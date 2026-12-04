"""Spot-check CSV rows against the archive: status 200 and the recorded size.

    python3 tools/verify.py [n] [--family coloros]
"""
import csv, os, random, sys, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")


def main():
    n = 30
    fam = None
    args = sys.argv[1:]
    if args and args[0].isdigit():
        n = int(args[0])
    if "--family" in args:
        fam = args[args.index("--family") + 1]
    path = os.path.join(ROOT, "csv", f"{fam}.csv" if fam else "all-oems.csv")
    rows = list(csv.DictReader(open(path)))
    random.seed(11)
    if n < len(rows):
        rows = random.sample(rows, n)

    def chk(r):
        url = r["source_url"].split("dumps.tadiphone.dev", 1)[1]
        res = fetch.headers_only(url)
        return r, res["status"] == 200 and res["length"] == int(r["size_bytes"]), res

    ok = 0
    with cf.ThreadPoolExecutor(3) as ex:
        for r, good, res in ex.map(chk, rows):
            ok += bool(good)
            if not good:
                print("FAIL", r["family"], r["repo"], r["path"], r["size_bytes"],
                      res["status"], res["length"])
    print(f"{ok}/{len(rows)} rows verified (HTTP 200 and matching size)")


if __name__ == "__main__":
    main()
