"""Stage 2: one summary page per dump repo -> newest Android 13+ build ref."""
import sys, os, json, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cg

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "..", "data", "repos.json")
OUT = os.path.join(HERE, "..", "data", "builds.json")


def one(job):
    vendor, repo = job
    try:
        title, refs, done = cg.repo_refs(vendor, repo)
    except Exception as e:
        return vendor, repo, {"error": str(e)}
    if not refs:
        return vendor, repo, {"error": "no refs", "title": title}
    scored = [(cg.android_of(r), r) for r in refs]
    scored = [(a, r) for a, r in scored if a]
    pick, droid = cg.latest_ref(refs), None
    if scored:
        modern = [x for x in scored if x[0] >= 13]
        if modern:
            pick = cg.latest_ref([r for _, r in modern])
            droid = cg.android_of(pick)
        else:
            droid = max(scored)[0]
    return vendor, repo, {"ref": pick, "android": droid, "title": title,
                          "nrefs": len(refs), "all_refs": refs}


if __name__ == "__main__":
    groups = json.load(open(IN))
    jobs = [(g, r) for g, rs in groups.items() for r in rs]
    out = {}
    done = 0
    with cf.ThreadPoolExecutor(5) as ex:
        for vendor, repo, rec in ex.map(one, jobs):
            out.setdefault(vendor, {})[repo] = rec
            done += 1
            if done % 100 == 0:
                print(f"  {done}/{len(jobs)}", flush=True)
    json.dump(out, open(OUT, "w"), indent=1)
    a13 = sum(1 for v in out.values() for r in v.values()
              if r.get("android") and r["android"] >= 13)
    print("repos", len(jobs), "android>=13", a13)
