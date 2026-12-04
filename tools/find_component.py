"""Does a named component exist anywhere in a vendor's dumps?

The per-device crawl only looks at the selected phones. This asks the narrower,
stronger question for a component a reader expects to exist — PowerGenie, ABE,
GuardElf, Phone Master — by trying its folder name in the app partitions of
every dump that vendor has.

    python3 tools/find_component.py PowerGenie honor huawei
"""
import sys, os, json, re, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
APPDIRS = ("app", "priv-app", "del-app", "product/app", "product/priv-app")


def sweep(name, vendor, repos):
    out = []
    for repo, rec in repos.items():
        ref = rec.get("ref")
        if not ref:
            continue
        try:
            bs, _ = probe.bases(vendor, repo, ref)
        except Exception:
            continue
        for base in bs:
            for d in APPDIRS:
                for cand in (name, f"{name}Global"):
                    st, inner, _ = probe.index(vendor, repo, f"{base}/{d}/{cand}", ref)
                    if st == 200 and inner:
                        out.append({"vendor": vendor, "repo": repo, "ref": ref,
                                    "path": f"{base}/{d}/{cand}",
                                    "files": inner,
                                    "android": rec.get("android")})
    return out


def main():
    name = sys.argv[1]
    vendors = sys.argv[2:]
    allrepos = json.load(open(os.path.join(ROOT, "data", "repos.json")))
    builds = json.load(open(os.path.join(ROOT, "data", "builds.json")))
    jobs = []
    minver = int(os.environ.get("MIN_ANDROID", "13"))
    for v in vendors:
        repos = builds.get(v, {})
        for repo, rec in repos.items():
            if (rec.get("android") or 0) < minver:
                continue
            jobs.append((v, repo, rec))
    print(f"searching {len(jobs)} dumps of {', '.join(vendors)} for {name}",
          flush=True)
    hits = []
    with cf.ThreadPoolExecutor(3) as ex:
        for res in ex.map(lambda j: sweep(name, j[0], {j[1]: j[2]}), jobs):
            hits += res
    for h in hits:
        print(f"  {h['vendor']}/{h['repo']} (android {h['android']}): {h['path']} "
              f"{h['files'][:3]}")
    print(f"{len(hits)} dumps contain a {name} folder")


if __name__ == "__main__":
    main()
