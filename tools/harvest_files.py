"""Find and extract every component file small enough to survive the cap.

The archive truncates responses at ~24 KB, so a file is only obtainable if it
fits. This walks each family's dumps, matches names broadly (not just the
catalogue), measures each candidate with a headers-only probe, and extracts
whatever is under the cap — verifying every saved byte against the git blob
SHA-1 the archive itself reports.
"""
import sys, os, json, re, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe, extract

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SEL = os.path.join(ROOT, "data", "selection.json")
CAP = 24600

DIRS = ["priv-app", "app", "del-app", "framework", "bin", "xbin", "overlay"]
NAME = re.compile(r"power|thermal|freez|greeze|guard|hans|athena|iaware|sdhms|lool"
                  r"|smartmanager|powermaster|mobilemanager|phonemaster|\babe\b|battery"
                  r"|clean|boost|saver|doze|suspend|cpufreq|governor|idle", re.I)
KEEP = re.compile(r"\.(jar|apk|sh|rc|xml|json|conf|cfg|so|txt|prop|bin)$", re.I)
SKIP = re.compile(r"fsv_meta|\.odex$|\.vdex$|\.oat$|/oat/|load_policy", re.I)


def sizes_for(vendor, repo, ref, path):
    """(status, size) for a file, cached."""
    return probe.size_of(vendor, repo, path, ref)


def walk(dev):
    """All candidate files (path, size) under the dump, names matching NAME."""
    vendor, repo, ref = dev["vendor"], dev["repo"], dev["ref"]
    out = []
    try:
        bs, _ = probe.bases(vendor, repo, ref)
    except Exception as e:
        return out, str(e)
    for base in bs:
        for d in DIRS:
            p = f"{base}/{d}"
            try:
                st, names, complete = probe.index(vendor, repo, p, ref)
            except Exception:
                continue
            if st != 200:
                continue
            for n in names:
                if d in ("priv-app", "app", "del-app"):
                    if not NAME.search(n):
                        continue
                    st2, inner, _ = probe.index(vendor, repo, f"{p}/{n}", ref)
                    for f in inner:
                        if f.lower().endswith((".apk", ".jar")):
                            out.append(f"{p}/{n}/{f}")
                elif NAME.search(n) and KEEP.search(n):
                    out.append(f"{p}/{n}")
    return out, None


def already():
    done = set()
    path = os.path.join(ROOT, "files", "manifest.jsonl")
    if os.path.exists(path):
        for line in open(path):
            try:
                r = json.loads(line)
            except Exception:
                continue
            done.add((r["vendor"], r["repo"], r["path"]))
    return done


def harvest(job):
    dev, family = job
    done = already()
    vendor, repo, ref = dev["vendor"], dev["repo"], dev["ref"]
    paths, err = walk(dev)
    taken, rejected = [], []
    paths = [p for p in paths if not SKIP.search(p)
             and (vendor, repo, p) not in done]
    for p in paths:
        sz = sizes_for(vendor, repo, ref, p)
        if sz["status"] != 200 or not sz["length"]:
            continue
        if sz["length"] > CAP:
            rejected.append((p, sz["length"]))
            continue
        try:
            ok, info = extract.extract(vendor, repo, ref, p)
        except Exception as e:
            ok, info = False, {"vendor": vendor, "repo": repo, "path": p,
                               "ok": False, "reason": f"error {e}"}
        info["family"] = family
        info["device"] = dev.get("market") or dev.get("model") or repo
        info["tier"] = dev.get("tier", "")
        info["android"] = dev.get("release") or dev.get("android")
        extract.log(info)
        if ok:
            taken.append(info)
        else:
            rejected.append((p, sz["length"]))
    return {"family": family, "vendor": vendor, "repo": repo, "ref": ref,
            "saved": len(taken), "rejected": len(rejected),
            "files": [t.get("saved") for t in taken]}


def main():
    sel = json.load(open(SEL))
    only = sys.argv[1:] or None
    jobs = []
    for fam in sel:
        if only and fam["id"] not in only:
            continue
        # one device per tier per family keeps this bounded
        seen_tiers = set()
        for d in fam["devices"]:
            t = d.get("tier") or "untiered"
            if t in seen_tiers:
                continue
            seen_tiers.add(t)
            jobs.append((d, fam["id"]))
    print(f"devices {len(jobs)}", flush=True)
    os.makedirs(os.path.join(ROOT, "data"), exist_ok=True)
    results = []
    with cf.ThreadPoolExecutor(2) as ex:
        for i, r in enumerate(ex.map(harvest, jobs), 1):
            results.append(r)
            print(f"  {i}/{len(jobs)} {r['family']:11} {r['vendor']}/{r['repo']:18} "
                  f"saved={r['saved']:2} over_cap={r['rejected']:3}", flush=True)
    json.dump(results, open(os.path.join(ROOT, "data", "extracted.json"), "w"), indent=1)


if __name__ == "__main__":
    main()
