"""Append the 'extracted files' section to README.md from files/manifest.jsonl."""
import json, os, collections

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
MANIFEST = os.path.join(ROOT, "files", "manifest.jsonl")


def main():
    rows = [json.loads(l) for l in open(MANIFEST)]
    rows.sort(key=lambda r: (r["family"], -r["size"]))
    total = sum(r["size"] for r in rows)
    fams = collections.Counter(r["family"] for r in rows)

    table = ["| family | extracted | what it is |", "| --- | --- | --- |"]
    for fam in sorted(fams):
        names = sorted({r["path"].split("/")[-1] for r in rows if r["family"] == fam})
        shown = ", ".join(f"`{n}`" for n in names[:6])
        more = f" (+{len(names) - 6} more)" if len(names) > 6 else ""
        table.append(f"| {fam} | {fams[fam]} | {shown}{more} |")

    section = f"""## Extracted files

`files/` holds {len(rows)} real files ({total:,} bytes) pulled out of the dumps —
not paths, actual bytes. Each one is verified against the git blob SHA-1 the
archive reports in its `ETag`, so a truncated transfer cannot pass as a complete
file; `files/manifest.jsonl` carries the SHA-1, size, source URL and the dumps
each file was seen on, and `files/INDEX.md` lists them with links.

{chr(10).join(table)}

Some of what is here is exactly the thing worth reading: Honor's `thermal_policy_*.conf`
and `power_app_cfg.xml` tables, `task_profiles.json` and `cgroups.json` (the
cgroup profiles AOSP's `CachedAppOptimizer` freezes processes into), Sony's
`com.sonymobile.thermal_engine.jar` and `sysmonservice.thermal_impl.jar`,
Samsung's `com.sec.android.sdhmssdk.framework-v1.jar` (Device Health Manager),
Transsion's `screenfreezedetect.jar` and `tranaipowerlabservice.jar`, ColorOS's
`thermald`, `subsys-power-plugin.jar` and `thermalmntcfg` jar, and working
`PowerSaveMode.apk`s from Sony, nubia and others.

### What could not be extracted, and why

The archive truncates every response. Measured on 2026-12-04, against
`dumps.tadiphone.dev` directly:

| attempt | bytes delivered | file wanted |
| --- | --- | --- |
| `GET` plain view, `system_ext/bin/hans` | 24 227 | 35 264 |
| `GET` plain view, Samsung `services.jar` | 24 216 | 24 615 992 |
| `POST` `git-upload-pack`, same blob | 10 916 | 35 264 (pack) |
| `git clone --single-branch` of one dump | 172 032 then stall | whole repo |

and it does not move for: a browser User-Agent, an 8 MB socket receive buffer,
HTTP/1.0 vs 1.1 vs 2, TLS 1.2 vs 1.3, `Range` requests (ignored — the server
answers `200` from byte zero), a cache-busting query string, a forged
`X-Forwarded-For`, a reduced TCP MSS, `side-band-64k`, `no-progress`, git
protocol v2, or fetching through two independent third-party proxies (one of
which returned 24 196 bytes — the same cut, from its own network). The value is
deterministic per request shape and repeats exactly on every retry.

So `oplus-services.jar` (20 MB, the Hans freezer), `services.jar` (24 MB,
Freecess / CachedAppOptimizer), `PowerKeeper.apk`, `Athena.apk`, `HnIAware.apk`
and the rest of the multi-megabyte components cannot be pulled here. Only files
that fit under the cut arrive whole, which is what `files/` contains.

### Getting the rest

`tools/fetch_components.py` is the same verified fetch pointed at the CSVs, so it
can be run wherever the archive is not cut short:

```sh
python3 tools/fetch_components.py --family coloros        # one per component
python3 tools/fetch_components.py --component "Hans freezer"
python3 tools/fetch_components.py --family oneui --max-size 25000000 --all
```

It prints `CUT <family> <size> <path> — truncated at N of M` for anything the
host cut, and saves only bytes whose SHA-1 matches. If those lines still say
`truncated at 24216 of 24615992` on another network, the cut is at the origin
and the file is not obtainable over HTTP at all.

"""
    path = os.path.join(ROOT, "README.md")
    body = open(path).read()
    marker = "## Re-running"
    if "## Extracted files" in body:
        start = body.index("## Extracted files")
        end = body.index(marker, start)
        body = body[:start] + section + body[end:]
    else:
        body = body.replace(marker, section + marker)
    body = body.replace(
        "python3 tools/verify.py 30           # re-check rows against the archive",
        "python3 tools/verify.py 30           # re-check rows against the archive\n"
        "python3 tools/harvest_files.py       # extract component files (verified)\n"
        "python3 tools/harvest_configs.py     # extract power/thermal configs\n"
        "python3 tools/organize.py            # lay files/ out and write INDEX.md\n"
        "python3 tools/fetch_components.py --family coloros   # fetch + verify")
    open(path, "w").write(body)
    print("README.md: extracted-files section written")


if __name__ == "__main__":
    main()
