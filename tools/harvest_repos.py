"""Stage 1: every dump repo under every Android OEM group, paged through cgit."""
import sys, re, os, json, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cg

GROUPS = """oplus oppo oneplus realme xiaomi redmi poco blackshark vivo iqoo samsung huawei honor
tecno infinix itel camfone asus meizu google motorola sony nothing fairphone essential razer lge
lenovo nubia zte tcl hmd nokia sharp kyocera hisense coolpad gionee micromax lava karbonn bq
wiko umidigi oukitel doogee blackview ulefone cubot android mi mblu meitu smartisan jio reliance
multilaser allcall vsmart blackberry cat""".split()

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "repos.json")


def group_repos(g, hard_pages=40):
    seen, ofs = [], 0
    for _ in range(hard_pages):
        q = "" if ofs == 0 else f"?ofs={ofs}"
        try:
            st, h, done, _ = cg.page(f"/dumps/{g}/{q}")
        except Exception as e:
            print(f"  ! {g} ofs={ofs}: {e}")
            break
        batch = list(dict.fromkeys(
            re.findall(r"href='/dumps/" + g + r"/([^/']+)/'", h)))
        new = [r for r in batch if r not in seen]
        if not new:
            break
        seen += new
        ofs += len(batch)
        if len(batch) < 40:
            break
    return g, seen


def summary(vendor, repo):
    """(status, latest_ref, android, title)"""
    try:
        title, refs, done = cg.repo_refs(vendor, repo)
    except Exception as e:
        return {"repo": repo, "error": str(e)}
    best = cg.latest_ref(refs) if refs else None
    # prefer the newest build that is Android >= 13, else the newest build
    droid = None
    pick = best
    scored = []
    for r in refs:
        a = cg.android_of(r)
        if a:
            scored.append((a, r))
    if scored:
        a13 = [x for x in scored if x[0] >= 13]
        if a13:
            pick = cg.latest_ref([x[1] for x in a13])
            droid = cg.android_of(pick)
        else:
            droid = max(scored)[0]
    return {"repo": repo, "ref": pick, "android": droid, "title": title,
            "nrefs": len(refs)}


def main():
    groups = {}
    with cf.ThreadPoolExecutor(4) as ex:
        for g, repos in ex.map(group_repos, GROUPS):
            groups[g] = repos
            print(f"{g:12} {len(repos)} repos")
    json.dump(groups, open(OUT, "w"), indent=1)
    print("TOTAL", sum(len(v) for v in groups.values()))


if __name__ == "__main__":
    main()
