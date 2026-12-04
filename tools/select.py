"""Pick up to two phones per tier per OEM family, preferring Android 13+.

Where an OEM's dumps carry no market name and no recognisable model number
(Huawei, Honor, vivo, ZTE, TCL, Transsion), the rows stay untiered or fall back
to the newest available dump with an `old` flag. Nothing is guessed into a tier.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import tier as ti

HERE = os.path.dirname(os.path.abspath(__file__))
IDENT = os.path.join(HERE, "..", "data", "identity.json")
BUILDS = os.path.join(HERE, "..", "data", "builds.json")
OUT = os.path.join(HERE, "..", "data", "selection.json")

FAMILIES = [
    ("coloros", "OPPO / OnePlus / Realme", "ColorOS / OxygenOS / Realme UI",
     ["oppo", "oneplus", "realme", "oplus"], 2),
    ("hyperos", "Xiaomi / Redmi / POCO", "MIUI / HyperOS", ["xiaomi", "redmi", "poco"], 2),
    ("oneui", "Samsung", "One UI", ["samsung"], 2),
    ("magicos", "Honor", "MagicOS", ["honor"], 2),
    ("funtouch", "vivo / iQOO", "Funtouch OS / OriginOS", ["vivo", "iqoo"], 2),
    ("hios", "Tecno / Infinix / itel", "HiOS / XOS / itel OS",
     ["tecno", "infinix", "itel", "camfone"], 2),
    ("zenui", "ASUS", "ZenUI / ROG UI", ["asus"], 2),
    ("flyme", "Meizu", "Flyme", ["meizu"], 2),
    ("myux", "Motorola", "My UX", ["motorola"], 2),
    ("zui", "Lenovo", "ZUI", ["lenovo"], 2),
    ("myos", "nubia / RedMagic", "MyOS / RedMagic OS", ["nubia"], 2),
    ("emui", "Huawei", "EMUI / HarmonyOS", ["huawei", "kirin710", "kirin970"], 2),
    ("joyui", "Black Shark", "JOYUI", ["blackshark"], 2),
    ("hmdnokia", "HMD / Nokia", "near-AOSP", ["hmd", "nokia"], 2),
    ("sony", "Sony", "near-AOSP", ["sony"], 2),
    ("nothing", "Nothing", "Nothing OS", ["nothing"], 2),
    ("pixel", "Google Pixel", "Pixel / AOSP", ["google"], 2),
    ("lgux", "LG", "LG UX", ["lge"], 2),
    ("fairphone", "Fairphone", "near-AOSP", ["fairphone"], 2),
    ("tclui", "TCL", "TCL UI", ["tcl"], 2),
    ("zte", "ZTE", "MyOS", ["zte"], 2),
    ("aosp", "AOSP reference", "AOSP", ["android"], 1),
    ("others", "long-tail OEMs", "vendor Android forks",
     ["bq", "wiko", "umidigi", "oukitel", "doogee", "blackview", "ulefone", "cubot",
      "coolpad", "gionee", "micromax", "lava", "karbonn", "multilaser", "allcall",
      "vsmart", "mblu", "meitu", "smartisan", "jio", "reliance", "essential",
      "razer", "cat", "blackberry", "sharp", "kyocera", "hisense"], 2),
]


def main():
    ident = json.load(open(IDENT))
    builds = json.load(open(BUILDS))
    out = []
    for fid, label, skin, vendors, quota in FAMILIES:
        picks = []
        for v in vendors:
            for repo, rec in sorted(builds.get(v, {}).items()):
                merged = dict(rec)
                merged.update(ident.get(v, {}).get(repo, {}))
                merged["vendor"] = v
                merged["repo"] = repo
                merged["market"] = merged.get("market", "")
                merged["model"] = merged.get("model", "") or merged.get("repo", "")
                merged["tier"] = ti.classify(v, merged["market"], merged["model"])
                picks.append(merged)
        fresh = [r for r in picks if (r.get("android") or 0) >= 13]
        chosen, seen_rows = [], set()

        def take(rs, n, **extra):
            k = 0
            for r in rs:
                key = (r.get("market") or r.get("model") or r["repo"]).lower()
                if key in seen_rows:
                    continue
                seen_rows.add(key)
                chosen.append(dict(r, **extra))
                k += 1
                if k >= n:
                    break

        for want in ("low", "mid", "high"):
            pool = [r for r in fresh if r["tier"] == want]
            pool.sort(key=lambda r: (-(r.get("android") or 0), not r.get("market"),
                                     r["vendor"], r["repo"]))
            take(pool, quota)
        if not chosen:
            old = sorted(picks, key=lambda r: (-(r.get("android") or 0), r["repo"]))
            take(old, quota, old=True)
        # one untiered device per vendor, so a vendor is never silently absent
        have = {c["vendor"] for c in chosen}
        for v in vendors:
            if v in have:
                continue
            pool = sorted([r for r in picks if r["vendor"] == v],
                          key=lambda r: (-(r.get("android") or 0), r["repo"]))
            take(pool, 1, old=(pool and (pool[0].get("android") or 0) < 13))
        out.append({"id": fid, "oem": label, "skin": skin, "devices": chosen})
        tiers = {}
        for r in chosen:
            k = (r.get("tier") or "untiered") + ("<13" if r.get("old") else "")
            tiers[k] = tiers.get(k, 0) + 1
        print(f"{fid:11} {label:26} {tiers}")

    if True:
        # the long tail: a sample of distinct vendors instead of tiers
        fam = next(f for f in out if f["id"] == "others")
        seen = {d["vendor"] for d in fam["devices"]}
        extra = []
        for v in FAMILIES[-1][3]:
            if v in seen:
                continue
            pool = sorted([r for r in _picks_for(v, ident, builds, ti)],
                          key=lambda r: (-(r.get("android") or 0), r["repo"]))
            if pool:
                extra.append(dict(pool[0], old=(pool[0].get("android") or 0) < 13))
        fam["devices"] += extra[:8]

    json.dump(out, open(OUT, "w"), indent=1)
    print("total devices", sum(len(f["devices"]) for f in out))


def _picks_for(v, ident, builds, ti):
    picks = []
    for repo, rec in sorted(builds.get(v, {}).items()):
        merged = dict(rec)
        merged.update(ident.get(v, {}).get(repo, {}))
        merged.update(vendor=v, repo=repo)
        merged["market"] = merged.get("market", "")
        merged["model"] = merged.get("model", "") or repo
        merged["tier"] = ti.classify(v, merged["market"], merged["model"])
        picks.append(merged)
    return picks


if __name__ == "__main__":
    main()
