"""Lay the extracted files out per family and write an index.

Files are moved to `files/<family>/<vendor>_<repo>/<path inside the dump>`, and
identical blobs are stored once: the manifest records every dump a file came
from, so the index can say "seen on 4 dumps" without keeping four copies.
"""
import sys, os, json, hashlib, collections, shutil

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
FILES = os.path.join(ROOT, "files")
MANIFEST = os.path.join(FILES, "manifest.jsonl")


def load():
    out = []
    for line in open(MANIFEST):
        try:
            out.append(json.loads(line))
        except Exception:
            continue
    return [r for r in out if r.get("ok")]


def main():
    rows = load()
    by_sha = collections.defaultdict(list)
    for r in rows:
        by_sha[r["sha1"]].append(r)

    kept = []
    for sha, group in by_sha.items():
        first = sorted(group, key=lambda r: (r["family"], r["vendor"], r["repo"],
                                             r["path"]))[0]
        src = os.path.join(FILES, first["saved"])
        if not os.path.exists(src):
            # find any surviving copy
            alt = [g for g in group if os.path.exists(os.path.join(FILES, g["saved"]))]
            if not alt:
                continue
            first, src = alt[0], os.path.join(FILES, alt[0]["saved"])
        dest_rel = os.path.join(first["family"], f"{first['vendor']}_{first['repo']}",
                                first["path"])
        dest = os.path.join(FILES, dest_rel)
        os.makedirs(os.path.dirname(dest), exist_ok=True)
        if os.path.abspath(src) != os.path.abspath(dest):
            shutil.move(src, dest)
        first["saved"] = dest_rel
        first["sources"] = sorted({f"{g['vendor']}/{g['repo']}" for g in group})
        first["dump_count"] = len(first["sources"])
        kept.append(first)

    # drop the now-empty old directories
    for name in os.listdir(FILES):
        p = os.path.join(FILES, name)
        if os.path.isdir(p) and name not in {r["family"] for r in kept}:
            shutil.rmtree(p, ignore_errors=True)

    kept.sort(key=lambda r: (r["family"], r["path"]))
    with open(MANIFEST, "w") as fh:
        for r in kept:
            fh.write(json.dumps(r) + "\n")

    lines = ["# Extracted files",
             "",
             "Every file here was pulled from dumps.tadiphone.dev and verified: the",
             "SHA-1 of the bytes matches the git blob id the archive reports in its",
             "`ETag`, so a truncated transfer cannot pass as a complete file.",
             "",
             f"{len(kept)} files, {sum(r['size'] for r in kept)} bytes.",
             "",
             "| family | file | size | component | from |",
             "| --- | --- | --- | --- | --- |"]
    for r in kept:
        lines.append(
            f"| {r['family']} | [{r['path'].split('/')[-1]}]({r['saved']}) | {r['size']} | "
            f"{r.get('component', '')[:60]} | {', '.join(r['sources'][:3])} |")
    lines += ["", "## Source URLs", ""]
    for r in kept:
        url = (f"https://dumps.tadiphone.dev/dumps/{r['vendor']}/{r['repo']}"
               f"/plain/{r['path']}?h={r['ref']}")
        lines.append(f"- `{r['path'].split('/')[-1]}` ({r['sha1']}) — {url}")
    open(os.path.join(FILES, "INDEX.md"), "w").write("\n".join(lines) + "\n")

    fams = collections.Counter(r["family"] for r in kept)
    print(f"{len(kept)} unique files")
    for f, n in sorted(fams.items()):
        print(f"  {f:11} {n}")


if __name__ == "__main__":
    main()
