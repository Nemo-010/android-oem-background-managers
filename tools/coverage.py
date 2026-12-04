"""Generate README.md and a per-OEM coverage table from the crawl output."""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SEL = os.path.join(ROOT, "data", "selection.json")
FIND = os.path.join(ROOT, "data", "findings.jsonl")

ORDER = ["coloros", "hyperos", "oneui", "magicos", "emui", "funtouch", "hios",
         "zenui", "flyme", "myux", "zui", "myos", "zte", "hmdnokia", "sony",
         "nothing", "pixel", "lgux", "fairphone", "joyui", "tclui", "aosp", "others"]


def main():
    sel = json.load(open(SEL))
    fams = {f["id"]: f for f in sel}
    recs = {}
    for line in open(FIND):
        r = json.loads(line)
        recs[(r["family"], r["device"]["vendor"], r["device"]["repo"])] = r

    rows = []
    for fid in ORDER:
        fam = fams.get(fid)
        if not fam:
            continue
        devs = fam["devices"]
        nfiles = sum(len(recs.get((fid, d["vendor"], d["repo"]), {}).get("rows", []))
                     for d in devs)
        tiers = collections.Counter(d.get("tier") or "untiered" for d in devs)
        rel = sorted({str(d.get("release") or d.get("android") or "?") for d in devs})
        rows.append((fid, fam["oem"], fam["skin"], len(devs), nfiles,
                     ", ".join(f"{k}:{v}" for k, v in sorted(tiers.items())),
                     ", ".join(rel)))
    with open(os.path.join(ROOT, "coverage.csv"), "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["family", "oem", "skin", "devices", "files", "tiers", "android"])
        w.writerows(rows)
    for r in rows:
        print(r)


if __name__ == "__main__":
    main()
