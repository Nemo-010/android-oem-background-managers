"""Second extraction pass: config and policy files under */etc.

Power/thermal behaviour often lives in small text configs (`powerhint.json`,
`power_profile.xml`, `thermal-engine.conf`) rather than in an app or jar. Those
are small enough to survive the archive's ~24 KB truncation, so they are worth
collecting for the families whose component binaries are too big to fetch.
"""
import sys, os, json, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe, extract

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SEL = os.path.join(ROOT, "data", "selection.json")
CAP = 24600

ETC_DIRS = ["etc", "etc/permissions", "etc/sysconfig", "etc/power", "etc/thermal",
            "etc/init", "vendor/etc", "etc/init.d"]
NAME_Y = ["powerhint", "power_profile", "thermal", "power", "battery", "doze",
          "suspend", "cpufreq", "freez", "iaware", "smartpower"]


def scan(dev, family, want_terms=("power", "thermal", "batter", "doze", "suspend",
                                  "cpufreq", "iaware", "freez", "task_profiles", "cgroups"),
         want_suffixes=(".json", ".xml", ".conf", ".cfg", ".txt", ".sh")):
    vendor, repo, ref = dev["vendor"], dev["repo"], dev["ref"]
    saved = []
    try:
        bs, _ = probe.bases(vendor, repo, ref)
    except Exception:
        return saved
    for base in bs:
        for d in ETC_DIRS:
            p = f"{base}/{d}"
            try:
                st, names, complete = probe.index(vendor, repo, p, ref)
            except Exception:
                continue
            if st != 200:
                continue
            for n in names:
                low = n.lower()
                if not low.endswith(want_suffixes):
                    continue
                if want_terms and not any(t in low for t in want_terms):
                    continue
                full = f"{p}/{n}"
                sz = probe.size_of(vendor, repo, full, ref)
                if sz["status"] != 200 or not sz["length"] or sz["length"] > CAP:
                    continue
                try:
                    ok, info = extract.extract(vendor, repo, ref, full)
                except Exception as e:
                    ok, info = False, {"vendor": vendor, "repo": repo, "path": full,
                                       "ok": False, "reason": str(e)}
                info.update(family=family,
                            device=dev.get("market") or dev.get("model") or repo,
                            tier=dev.get("tier", ""),
                            android=dev.get("release") or dev.get("android"))
                extract.log(info)
                if ok:
                    saved.append(info)
    return saved


def main():
    sel = json.load(open(SEL))
    only = sys.argv[1:] or None
    jobs = []
    for fam in sel:
        if only and fam["id"] not in only:
            continue
        for d in fam["devices"][:2]:
            jobs.append((d, fam["id"]))
    print("devices", len(jobs), flush=True)
    total = 0
    with cf.ThreadPoolExecutor(2) as ex:
        for i, saved in enumerate(ex.map(lambda j: scan(j[0], j[1]), jobs), 1):
            total += len(saved)
            print(f"  {i}/{len(jobs)} {jobs[i-1][1]:11} saved={len(saved)}", flush=True)
    print("saved", total)


if __name__ == "__main__":
    main()
