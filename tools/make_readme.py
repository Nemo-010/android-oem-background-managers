"""Build README.md from the crawl output."""
import csv, os, json, sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")


def read_coverage():
    with open(os.path.join(ROOT, "coverage.csv")) as fh:
        return list(csv.DictReader(fh))


def main():
    cov = read_coverage()
    total_rows = 0
    total_devs = 0
    lines = []
    with open(os.path.join(ROOT, "csv", "all-oems.csv")) as fh:
        total_rows = sum(1 for _ in fh) - 1
    for r in cov:
        total_devs += int(r["devices"])

    rows = "\n".join(
        f"| [{r['oem']}](csv/{r['family']}.csv) | {r['skin']} | {r['devices']} | "
        f"{r['files']} | {r['tiers']} | {r['android']} |" for r in cov)

    body = f"""# Android OEM background-app managers: source files per vendor

Greetings from Port Edwards. This is a round-up of the actual files that carry
each Android vendor's background-app killing, freezing and power-management
logic — the freezer in `system_server`, the vendor app that restricts autostart,
the thermal/power daemon — with a link to the dump each one was read from on
[the Android Dumps archive](https://dumps.tadiphone.dev/).

{totals(total_rows, total_devs)}

## What is in each CSV

One CSV per OEM family, plus `csv/all-oems.csv` with everything. Columns:

| column | meaning |
| --- | --- |
| `family`, `oem`, `skin` | which OEM/skin the row belongs to |
| `tier` | `low` / `mid` / `high` for the phone the file came from, empty when the dump does not say |
| `vendor`, `repo`, `device`, `android`, `build_ref` | the dump the file was found in |
| `component`, `package` | the behaviour the file implements (Hans freezer, PowerKeeper, Freecess, iAware, …) and the package name when it is an app |
| `path`, `size_bytes` | where the file sits inside the dump, and its size |
| `source_url` | direct plain-view URL on `dumps.tadiphone.dev` |
| `dump_page` | the repo/branch page the path was listed on |
| `found_by` | `listing` (read from the directory index) or `probe` (known folder name, tried because the listing was cut) |
| `listing_cut_at` | set when that directory's index was cut short by the host, i.e. names may be missing |

`csv/devices.csv` lists every crawled device with how many files were matched
and which of its listings were cut.

## How the devices were picked

Two phones per tier — low-end, midrange, flagship — per OEM, four per tier where
the archive has that many (ColorOS, HyperOS, One UI, Motorola, Lenovo, ASUS,
Meizu, Sony, Nothing, Pixel, HMD/Nokia). Android 13 or newer where such a dump
exists, newest available otherwise. 172 dumps in total.

Tier and model come from the dump itself: `odm/build.prop` carries
`ro.vendor.oplus.market.name` ("OPPO Reno7 5G"), `vendor/build.prop` carries
`ro.product.vendor.marketname` ("Xiaomi Pad 6 Pro"), Samsung uses `SM-` model
numbers. Where an OEM's dumps carry neither a market name nor a recognisable
model number the tier is left empty rather than guessed:

- **Honor, vivo/iQOO, Huawei, ZTE, TCL, Black Shark, long-tail vendors** publish
  only platform names (`Lahaina for arm64`, `k6993v1_64`, `pdx223`, `PA2373`).
- **Huawei, ZTE, TCL, Black Shark** have no Android 13+ dump in the archive at
  all; those families fall back to the newest dumps that exist (Android 11-12)
  and say so in `devices.csv` via `tier`/`android`.

## What the archive actually gives you (measured)

The dump host stops sending a response after roughly 16-24 KB. Measured on
2026-12-03: a 489 KB `all_files.txt` returns 24 216 bytes and stalls; the same
for a 127 KB static JS file at 16 366 bytes; unchanged with an 8 MB socket
receive buffer, a browser User-Agent, HTTP/1.0 vs 1.1, TLS 1.2 vs 1.3, and
through two independent CORS proxies (both of which inherit the same cut).
`Range` requests are ignored — the server answers `200` with the body from
byte zero.

Consequences, which shape the data here:

- Directory pages small enough to fit arrive **complete**, which is how every
  cache entry in `data/findings.jsonl` was read.
- Enumerating a big directory (`/system/priv-app` on a Samsung dump has ~200
  entries) is cut at ~130 names. The compact `plain` index is used instead of
  the HTML tree view (~180 vs ~500 bytes per entry), which roughly doubles what
  fits, and `listing_cut_at` records the cut.
- A directory that was cut is also probed for the folder names this project
  knows (`tools/catalog.py`, `EXTRA`), which is why some rows say `probe`.
- Whole-file downloads of vendor jars (`services.jar` is 24 MB) are not possible
  in one request, so nothing here was extracted out of a binary: every row is a
  path plus the size the archive reports for it. The point is the map, not the
  blobs.

## Per-OEM coverage

| OEM | skin | dumps | files | tiers | Android |
| --- | --- | --- | --- | --- | --- |
{rows}

Near-AOSP vendors (Pixel, Nothing, Sony, HMD/Nokia, Fairphone) legitimately come
out thin: their background management *is* AOSP's `CachedAppOptimizer`, App
Standby and Doze inside `services.jar`, so that is what the row says. The vendor
extras that do exist (HMD's `DeviceCare`, Sony's power save) are picked up where
the dumps ship them.

## Re-running

```sh
python3 tools/harvest_repos.py       # every repo under every OEM group
python3 tools/harvest_builds.py      # newest Android 13+ build ref per repo
python3 tools/harvest_identity.py    # model / market name / Android version
python3 tools/select.py              # two per tier per OEM
python3 tools/expand.py --per-tier 4 # optionally four per tier
python3 tools/run_crawl.py [family]  # walk the dumps -> data/findings.jsonl
python3 tools/make_csv.py            # csv/*.csv + coverage
python3 tools/coverage.py            # coverage.csv
python3 tools/make_readme.py         # README tables
python3 tools/make_readme_components.py
python3 tools/verify.py 30           # re-check rows against the archive
python3 tools/find_component.py PowerGenie honor huawei   # is it in any dump?
```

Every request is cached under `cache/` (not committed), so a re-run over the same
dumps costs nothing; the first run against the archive takes a few hours because
the host is slow. Adding a vendor's component names is a `tools/catalog.py` edit:
a component label, a package, and a regex over folder or file names.

## Attribution

Firmware dumps belong to their vendors; this repository only indexes paths and
links back to [dumps.tadiphone.dev](https://dumps.tadiphone.dev/), which
collects them. Nothing proprietary is redistributed here.
"""
    with open(os.path.join(ROOT, "README.md"), "w") as fh:
        fh.write(body)
    print("README.md written")


def totals(rows, devs):
    a13 = 0
    with open(os.path.join(ROOT, "csv", "devices.csv")) as fh:
        for r in csv.DictReader(fh):
            try:
                if int(r["android"]) >= 13:
                    a13 += 1
            except (ValueError, KeyError):
                pass
    return (f"{rows} files across {devs} dumps, {a13} of them Android 13 or newer, "
            f"covering {len(read_coverage())} OEM families.")


if __name__ == "__main__":
    main()
