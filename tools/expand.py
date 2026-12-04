"""Second pass: add more phones per tier for the families whose dumps allow it.

Keeps everything already selected, appends up to `--per-tier N` tiered Android
13+ dumps per family, newest first, skipping duplicate model names.
"""
import sys, os, json, argparse
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tier as ti

HERE = os.path.dirname(os.path.abspath(__file__))
IDENT = os.path.join(HERE, "..", "data", "identity.json")
SEL = os.path.join(HERE, "..", "data", "selection.json")
# only families whose dumps name the phone: a platform name like k6993v1_64
# cannot be tiered, and inventing tiers is worse than having fewer rows
ALLOW = {"coloros", "hyperos", "oneui", "zenui", "flyme", "myux", "zui", "myos",
         "sony", "pixel", "nothing", "hmdnokia", "lgux", "fairphone"}

FAMILY_VENDORS = {
    "coloros": {"oppo", "oneplus", "realme", "oplus"},
    "hyperos": {"xiaomi", "redmi", "poco"},
    "oneui": {"samsung"},
    "zenui": {"asus"},
    "flyme": {"meizu"},
    "myux": {"motorola"},
    "zui": {"lenovo"},
    "myos": {"nubia"},
    "sony": {"sony"},
    "pixel": {"google"},
    "nothing": {"nothing"},
    "hmdnokia": {"hmd", "nokia"},
    "lgux": {"lge"},
    "fairphone": {"fairphone"},
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--per-tier", type=int, default=4)
    ap.add_argument("--cap", type=int, default=60)
    args = ap.parse_args()

    sel = json.load(open(SEL))
    ident = json.load(open(IDENT))
    added = 0
    fam_vendors = {}
    for fam in sel:
        if fam["id"] not in ALLOW:
            continue
        vset = {d["vendor"] for d in fam["devices"]}
        # the family's own vendors only: a Motorola dump has no business in the
        # Flyme CSV just because its tier matched
        vset |= FAMILY_VENDORS.get(fam["id"], set())
        have = {(d["vendor"], d["repo"]) for d in fam["devices"]}
        have_names = {(d.get("market") or d.get("model") or "").lower()
                      for d in fam["devices"]}
        for want in ("low", "mid", "high"):
            cur = sum(1 for d in fam["devices"] if d.get("tier") == want)
            if cur >= args.per_tier:
                continue
            pool = []
            for v, repos in ident.items():
                if v not in vset:
                    continue
                for repo, rec in repos.items():
                    if (v, repo) in have:
                        continue
                    t = ti.classify(v, rec.get("market", ""), rec.get("model", ""))
                    if t != want:
                        continue
                    pool.append(dict(rec, vendor=v, repo=repo, tier=t))
            pool.sort(key=lambda r: (-(r.get("android") or 0), not r.get("market"),
                                     r["vendor"], r["repo"]))
            for r in pool:
                if cur >= args.per_tier or added >= args.cap:
                    break
                nm = (r.get("market") or r.get("model") or "").lower()
                if nm in have_names or (r["vendor"], r["repo"]) in have:
                    continue
                have.add((r["vendor"], r["repo"]))
                have_names.add(nm)
                fam["devices"].append(r)
                cur += 1
                added += 1
    json.dump(sel, open(SEL, "w"), indent=1)
    print("added", added, "devices; total",
          sum(len(f["devices"]) for f in sel))


if __name__ == "__main__":
    main()
