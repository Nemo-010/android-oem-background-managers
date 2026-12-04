"""Crawl one dump: every file that carries an OEM background/freezer/power
component, with size and a source URL.

Discovery uses the `plain` directory index (about 180 bytes per entry, so ~130
entries fit under the host's ~24 KB per-response cap) instead of the tree view
(~500 bytes per entry). A listing that was cut short is recorded, and only
there are the catalogue's known folder names probed, so a component whose name
sorts past the cut is still found while requests stay few.
"""
import sys, os, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch, catalog

HERE = os.path.dirname(os.path.abspath(__file__))
CACHE = os.path.join(HERE, "..", "cache")
os.makedirs(CACHE, exist_ok=True)

PARTITIONS = ["system", "system_ext", "product", "vendor", "odm", "vendor_dlkm",
              "system_dlkm", "my_stock", "my_heytap", "my_product",
              "my_engineering", "my_preload", "my_bigball", "my_carrier",
              "my_region", "oem", "factory"]
APPDIRS = ["priv-app", "app", "del-app"]
OTHERDIRS = ["framework", "bin"]


def _key(kind, vendor, repo, path, ref):
    slug = re.sub(r"[^A-Za-z0-9_.-]", "_", f"{vendor}_{repo}_{path}_{ref}")[:170]
    return os.path.join(CACHE, f"{kind}_{slug}.json")


def index(vendor, repo, path, ref):
    """(status, [entry names], complete) via the compact plain index."""
    f = _key("idx", vendor, repo, path, ref)
    if os.path.exists(f):
        with open(f) as fh:
            c = json.load(fh)
        return c["status"], c["names"], c["complete"]
    r = fetch.fetch(f"/dumps/{vendor}/{repo}/plain/{path}?h={ref}", idle=3.0)
    names, complete = [], False
    if r["status"] == 200:
        body = r["body"].decode("utf-8", "replace")
        names = [n for n in re.findall(r"<li><a href='[^']*'>([^<]+)</a></li>", body)
                 if n != "../"]
        complete = "</html>" in body
    out = {"status": r["status"], "names": names, "complete": complete}
    if r["status"] in (200, 404):
        with open(f, "w") as fh:
            json.dump(out, fh)
    return r["status"], names, complete


def size_of(vendor, repo, path, ref):
    f = _key("sz", vendor, repo, path, ref)
    if os.path.exists(f):
        with open(f) as fh:
            return json.load(fh)
    r = fetch.headers_only(f"/dumps/{vendor}/{repo}/plain/{path}?h={ref}")
    out = {"status": r["status"], "length": r["length"]}
    if r["status"] in (200, 404):
        with open(f, "w") as fh:
            json.dump(out, fh)
    return out


def url_for(vendor, repo, path, ref):
    return f"https://dumps.tadiphone.dev/dumps/{vendor}/{repo}/plain/{path}?h={ref}"


def bases(vendor, repo, ref):
    st, names, complete = index(vendor, repo, "", ref)
    top = set(names)
    out = [p for p in PARTITIONS if p in top]
    if "system" in top:
        st2, sub, _ = index(vendor, repo, "system", ref)
        if "system" in sub:
            out = [("system/system" if p == "system" else p) for p in out]
    return out, complete


SKIP_SUFFIX = (".fsv_meta", ".vdex", ".odex", ".oat", ".prof", ".dm", ".prop")


def crawl(dev, family):
    vendor, repo, ref = dev["vendor"], dev["repo"], dev["ref"]
    needles = catalog.FAMILY.get(family, []) + catalog.GENERIC
    rows, listings, seen = [], {}, set()
    bs, root_complete = bases(vendor, repo, ref)

    def add(component, pkg, path, kind, found_by, cut):
        if path in seen or path.lower().endswith(SKIP_SUFFIX):
            return
        seen.add(path)
        sz = size_of(vendor, repo, path, ref)
        # a directory answers 200 with no length; only real files belong in the CSV
        if sz["status"] != 200 or sz["length"] is None:
            return
        rows.append({"component": component, "pkg": pkg, "path": path,
                     "size": sz["length"], "kind": kind, "found_by": found_by,
                     "listing_cut": cut, "url": url_for(vendor, repo, path, ref)})

    cut_dirs = []
    lookups = 0
    for base in bs:
        for d in APPDIRS + OTHERDIRS:
            p = f"{base}/{d}"
            st, names, complete = index(vendor, repo, p, ref)
            if st != 200 or not names:
                continue
            listings[p] = {"entries": len(names), "complete": complete}
            cut = None if complete else len(names)
            if not complete and d in APPDIRS:
                cut_dirs.append((base, d))
            for n in names:
                hits = [(c, k, pat) for c, k, pat in needles
                        if re.search(pat, n, re.I)]
                if not hits:
                    continue
                if d in OTHERDIRS:
                    add(hits[0][0], hits[0][1], f"{p}/{n}", d, "listing", cut)
                    continue
                if lookups >= 24:
                    add(hits[0][0], hits[0][1], f"{p}/{n}", d, "listing", cut)
                    continue
                lookups += 1
                st2, inner, _ = index(vendor, repo, f"{p}/{n}", ref)
                if st2 != 200:
                    add(hits[0][0], hits[0][1], f"{p}/{n}", d, "listing", cut)
                    continue
                for f in inner:
                    if f.lower().endswith((".apk", ".jar", ".odex", ".vdex", ".so")):
                        add(hits[0][0], hits[0][1], f"{p}/{n}/{f}", d, "listing", cut)

    # only where a listing stopped early: probe the names this project knows
    for base, d in cut_dirs:
        for component, pkg, folder in catalog.EXTRA.get(family, []):
            p = f"{base}/{d}/{folder}"
            st, inner, _ = index(vendor, repo, p, ref)
            if st != 200:
                continue
            for f in inner:
                add(component, pkg, f"{p}/{f}", d, "probe", None)

    return {"family": family, "device": dev, "rows": rows,
            "listings": listings, "root_complete": root_complete, "bases": bs}
