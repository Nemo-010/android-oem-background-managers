"""A whole-tree sweep of one dump repo: every directory that can hold a
power/background-management component, with truncation recorded per directory.

The origin cuts a response at ~24 KB, so a directory with more entries than that
arrives half-listed. `complete` says which ones; the CSVs carry that flag so a
reader knows a name may be missing rather than that it is absent.
"""
import sys, os, json
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cg

# directories that can hold framework jars / vendor apps / vendor binaries
INTERESTING_SUBDIRS = ["app", "priv-app", "del-app", "framework", "bin", "xbin",
                       "lib64", "overlay", "apex", "default-permissions"]


def roots(vendor, repo, ref):
    st, ents, done = cg.tree(vendor, repo, "", ref)
    return [n for k, n in ents if k == "dir"], done


def sweep(vendor, repo, ref, max_dirs=60, verbose=True):
    """Walk the top two levels and every interesting subdir found."""
    top, top_done = roots(vendor, repo, ref)
    found = {}
    queue = []
    for t in top:
        if t.startswith("/"):
            continue
        queue.append(t)
        if t in ("system",):
            queue.append("system/system")
    for t in top:
        for sub in INTERESTING_SUBDIRS:
            queue.append(f"{t}/{sub}")
    if "system" in top:
        for sub in INTERESTING_SUBDIRS:
            queue.append(f"system/system/{sub}")
    seen = set()
    for d in queue:
        if d in seen or len(seen) >= max_dirs:
            continue
        seen.add(d)
        try:
            st, ents, done = cg.tree(vendor, repo, d, ref)
        except Exception as e:
            found[d] = {"status": "ERR", "entries": [], "complete": False}
            continue
        if st != 200:
            continue
        found[d] = {"status": st, "complete": done,
                    "entries": [(k, n) for k, n in ents if not n.startswith("/")]}
        if verbose:
            print(f"  {d}: {len(found[d]['entries'])} entries complete={done}",
                  flush=True)
    return {"roots": top, "roots_complete": top_done, "dirs": found}


if __name__ == "__main__":
    vendor, repo = sys.argv[1], sys.argv[2]
    devices = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                          "..", "data", "devices.json")))
    ref = devices[vendor][repo]["ref"]
    print(f"{vendor}/{repo} @ {ref}")
    out = sweep(vendor, repo, ref)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                     "..", "cache", f"sweep_{vendor}_{repo}.json"), "w"),
              indent=1)
