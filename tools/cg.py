"""cgit navigation on top of fetch.py, with a JSON cache so re-runs are free."""
import sys, re, os, json, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import fetch

CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cache")
os.makedirs(CACHE, exist_ok=True)


def _ckey(path):
    import hashlib
    return os.path.join(CACHE, hashlib.sha1(path.encode()).hexdigest() + ".json")


def page(path, **kw):
    f = _ckey(path)
    if os.path.exists(f):
        with open(f) as fh:
            c = json.load(fh)
        return c["status"], c["body"], c["complete"], c["length"]
    r = None
    for attempt in range(6):
        r = fetch.fetch(path, **kw)
        if r["status"] == 429:
            time.sleep(5 * (attempt + 1))
            continue
        if r["status"] == 200 and len(r["body"]) < 8:
            # an empty body is the host's cached answer to somebody's HEAD; ask again
            r = fetch.fetch(path + ("&" if "?" in path else "?") + "_=" +
                            str(int(time.time() * 1000)), **kw)
            if r["status"] != 200 or len(r["body"]) < 8:
                time.sleep(2)
                continue
        break
    body = r["body"].decode("utf-8", "replace")
    cl = r["headers"].get("content-length")
    length = int(cl) if cl and cl.isdigit() else None
    if r["status"] == 200 and body:
        with open(f, "w") as fh:
            json.dump({"path": path, "status": r["status"], "complete": r["complete"],
                       "length": length, "body": body}, fh)
    return r["status"], body, r["complete"], length


def size(path):
    f = _ckey("size:" + path)
    if os.path.exists(f):
        with open(f) as fh:
            return json.load(fh)
    r = fetch.headers_only(path)
    rec = {"status": r["status"], "length": r["length"]}
    with open(f, "w") as fh:
        json.dump(rec, fh)
    return rec


def repo_refs(vendor, repo):
    """(title, [refs], page_complete) for a dump repo."""
    st, h, done, _ = page(f"/dumps/{vendor}/{repo}/")
    t = re.search(r"<title>([^<]*)</title>", h)
    refs = list(dict.fromkeys(re.findall(r"\?h=([^'&\">]+)", h)))
    return (t.group(1) if t else ""), refs, done


def latest_ref(refs):
    def k(r):
        n = re.findall(r"(\d{10,})", r)
        return (int(n[-1]) if n else 0, r)
    return sorted(refs, key=k)[-1] if refs else None


def android_of(ref):
    """Android version from a cgit branch name, e.g. `qssi-user-13-TP1A...`.

    Only the `user-N-` and `user N ` forms are trusted: other numbers in a build
    string are build IDs, and reading them as an Android version invents 18s.
    """
    m = (re.search(r"(?:^|[-_/])user[- ](\d+)(?=[-. _]|$)", ref or "")
         or re.search(r"\buser (\d+)\b", ref or ""))
    if not m:
        return None
    v = int(m.group(1))
    return v if 4 <= v <= 20 else None


def tree(vendor, repo, path, ref):
    """(status, [(kind, name)], complete)"""
    p = (f"/dumps/{vendor}/{repo}/tree/{path}?h={ref}" if path
         else f"/dumps/{vendor}/{repo}/tree/?h={ref}")
    st, h, done, _ = page(p)
    ents = [(k, n) for k, n in re.findall(
        r"<a class='ls-(dir|blob)[^']*' href='[^']+'>([^<]+)</a>", h)]
    return st, ents, done


def plain(vendor, repo, path, ref, limit=24000):
    """Text file body (may be truncated by the origin), plus completeness."""
    p = f"/dumps/{vendor}/{repo}/plain/{path}?h={ref}"
    st, h, done, ln = page(p)
    return st, h[:limit], done, ln


def exists(vendor, repo, path, ref):
    """(status, size) — cheap existence + size probe for one file."""
    p = f"/dumps/{vendor}/{repo}/plain/{path}?h={ref}"
    return size(p)
