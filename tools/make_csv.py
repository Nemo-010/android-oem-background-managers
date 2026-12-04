"""Turn the crawl into CSVs: one per OEM family, one combined, one device index."""
import sys, os, json, csv, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
SEL = os.path.join(ROOT, "data", "selection.json")
FIND = os.path.join(ROOT, "data", "findings.jsonl")
OUTDIR = os.path.join(ROOT, "csv")

COLS = ["family", "oem", "skin", "tier", "vendor", "repo", "device", "android",
        "build_ref", "component", "package", "path", "size_bytes",
        "source_url", "dump_page", "found_by", "listing_cut_at"]


def load():
    sel = json.load(open(SEL))
    fams = {f["id"]: f for f in sel}
    findings = []
    if os.path.exists(FIND):
        for line in open(FIND):
            try:
                findings.append(json.loads(line))
            except Exception:
                pass
    return fams, findings


def device_name(dev):
    return dev.get("market") or dev.get("model") or dev.get("repo")


def main():
    fams, findings = load()
    os.makedirs(OUTDIR, exist_ok=True)
    per_family = collections.defaultdict(list)
    device_rows = []
    for rec in findings:
        fam = fams.get(rec["family"], {})
        dev = rec["device"]
        base = {
            "family": rec["family"],
            "oem": fam.get("oem", ""),
            "skin": fam.get("skin", ""),
            "tier": dev.get("tier") or "",
            "vendor": dev["vendor"],
            "repo": dev["repo"],
            "device": device_name(dev),
            "android": dev.get("release") or dev.get("android") or "",
            "build_ref": dev["ref"],
            "dump_page": f"https://dumps.tadiphone.dev/dumps/{dev['vendor']}/{dev['repo']}/tree/?h={dev['ref']}",
        }
        for row in rec["rows"]:
            per_family[rec["family"]].append({**base,
                "component": row["component"],
                "package": row["pkg"],
                "path": row["path"],
                "size_bytes": row["size"] if row["size"] is not None else "",
                "source_url": row["url"],
                "found_by": row["found_by"],
                "listing_cut_at": row["listing_cut"] if row["listing_cut"] else "",
            })
        cuts = [k for k, v in (rec.get("listings") or {}).items() if not v.get("complete")]
        device_rows.append({**base, "files_found": len(rec["rows"]),
                            "listings_cut": ";".join(cuts)})

    for fam, rows in per_family.items():
        rows.sort(key=lambda r: (r["tier"], r["vendor"], r["repo"], r["path"]))
        with open(os.path.join(OUTDIR, f"{fam}.csv"), "w", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=COLS)
            w.writeheader()
            w.writerows(rows)
        print(f"{fam:11} {len(rows):4} rows  "
              f"{len({(r['vendor'], r['repo']) for r in rows})} devices")

    allrows = [r for rows in per_family.values() for r in rows]
    allrows.sort(key=lambda r: (r["family"], r["tier"], r["vendor"], r["repo"], r["path"]))
    with open(os.path.join(OUTDIR, "all-oems.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=COLS)
        w.writeheader()
        w.writerows(allrows)

    device_rows.sort(key=lambda r: (r["family"], r["tier"], r["vendor"], r["repo"]))
    dcols = ["family", "oem", "skin", "tier", "vendor", "repo", "device", "android",
             "files_found", "listings_cut", "build_ref", "dump_page"]
    with open(os.path.join(OUTDIR, "devices.csv"), "w", newline="") as fh:
        w = csv.DictWriter(fh, fieldnames=dcols)
        w.writeheader()
        for r in device_rows:
            w.writerow({k: r.get(k, "") for k in dcols})
    print("total rows", len(allrows), "devices", len(device_rows))


if __name__ == "__main__":
    main()
