"""Walk the selected dumps and record every file that carries an OEM's
background-app / freezer / power-management component.

Sizes come from the tree listing itself (cgit prints ls-size), so no file body is
downloaded; a row's URL is the plain view of the file on the dump server.
"""
import sys, os, json, re, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cg, catalog

HERE = os.path.dirname(os.path.abspath(__file__))
SEL = os.path.join(HERE, "..", "data", "selection.json")
OUT = os.path.join(HERE, "..", "data", "findings.jsonl")

BASE_PARTITIONS = ["system", "system_ext", "product", "vendor", "odm", "vendor_dlkm",
                   "system_dlkm", "my_stock", "my_heytap", "my_product",
                   "my_engineering", "my_preload", "my_bigball", "my_carrier",
                   "my_manifest", "my_region", "oem", "factory"]
APP_DIRS = ["app", "priv-app", "del-app", "preload", "overlay-app"]
BIN_DIRS = ["bin", "xbin"]
LIB_DIRS = ["framework"]

ROW_RE = re.compile(
    r"<tr><td class='ls-mode'>([^<]*)</td><td><a class='ls-(dir|blob)[^']*' "
    r"href='([^']+)'>([^<]+)</a>(?:[^<]*(?:<a [^>]*>[^<]*</a>[^<]*)*)</td>"
    r"(?:<td class='ls-size'>(\d+)</td>)?")


def entries(vendor, repo, path, ref):
    p = (f"/dumps/{vendor}/{repo}/tree/{path}?h={ref}" if path
         else f"/dumps/{vendor}/{repo}/tree/?h={ref}")
    st, html, done, _ = cg.page(p)
    if st != 200:
        return st, [], done
    out = []
    for mode, kind, href, name, size in ROW_RE.findall(html):
        if name.startswith("/"):
            continue
        out.append({"kind": kind, "name": name, "size": int(size) if size else None})
    return st, out, done


def url(vendor, repo, path, ref):
    return f"https://dumps.tadiphone.dev/dumps/{vendor}/{repo}/plain/{path}?h={ref}"


def crawl(dev, needles):
    vendor, repo, ref = dev["vendor"], dev["repo"], dev["ref"]
    rows, dirs_seen = [], {}
    st, root, root_done = entries(vendor, repo, "", ref)
    top = [e["name"] for e in root if e["kind"] == "dir"]
    bases = [b for b in BASE_PARTITIONS if b in top]
    if "system" in top:
        st2, sub, _ = entries(vendor, repo, "system", ref)
        if any(e["kind"] == "dir" and e["name"] == "system" for e in sub):
            bases = ["system/system" if b == "system" else b for b in bases]
    targets = []
    for b in bases:
        for d in APP_DIRS + LIB_DIRS + BIN_DIRS:
            targets.append(f"{b}/{d}")
    for d in targets:
        st, ents, done = entries(vendor, repo, d, ref)
        if st != 200 or not ents:
            continue
        dirs_seen[d] = {"complete": done, "n": len(ents)}
        shallow = d.rsplit("/", 1)[-1]
        for e in ents:
            name = e["name"]
            if e["kind"] == "blob":
                for comp, pkg, pat in needles:
                    if re.search(pat, name, re.I):
                        rows.append({"component": comp, "pkg": pkg,
                                     "path": f"{d}/{name}", "size": e["size"],
                                     "kind": shallow, "matched": name})
            elif e["kind"] == "dir" and shallow in ("app", "priv-app", "del-app", "preload"):
                hit = [(c, p, pat) for c, p, pat in needles
                       if re.search(pat, name, re.I)]
                if not hit:
                    continue
                st2, inner, _ = entries(vendor, repo, f"{d}/{name}", ref)
                for f in inner:
                    if f["kind"] == "blob" and f["name"].lower().endswith((".apk", ".jar")):
                        c, p, _pat = hit[0]
                        rows.append({"component": c, "pkg": p,
                                     "path": f"{d}/{name}/{f['name']}",
                                     "size": f["size"], "kind": shallow,
                                     "matched": name})
    return {"device": dev, "rows": rows, "dirs": dirs_seen,
            "root_complete": root_done}


def needles_for(family):
    return catalog.FAMILY.get(family, []) + catalog.GENERIC


def one(job):
    dev, family = job
    try:
        rec = crawl(dev, needles_for(family))
    except Exception as e:
        rec = {"device": dev, "rows": [], "dirs": {}, "error": str(e)}
    rec["family"] = family
    return rec


def main():
    sel = json.load(open(SEL))
    jobs = []
    for fam in sel:
        for d in fam["devices"]:
            jobs.append((d, fam["id"]))
    print("devices", len(jobs), flush=True)
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            try:
                r = json.loads(line)
            except Exception:
                continue
            done.add((r["family"], r["device"]["vendor"], r["device"]["repo"]))
    jobs = [j for j in jobs
            if (j[1], j[0]["vendor"], j[0]["repo"]) not in done]
    print("todo", len(jobs), flush=True)
    with open(OUT, "a") as fh:
        with cf.ThreadPoolExecutor(4) as ex:
            for i, rec in enumerate(ex.map(one, jobs), 1):
                fh.write(json.dumps(rec) + "\n")
                fh.flush()
                print(f"  {i}/{len(jobs)} {rec['family']} {rec['device']['repo']} "
                      f"rows={len(rec['rows'])}", flush=True)


if __name__ == "__main__":
    main()
