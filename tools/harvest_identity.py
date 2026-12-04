"""Stage 3b: real identity of each Android 13+ dump.

A dump is often one partition of a build, so the model string in
/system/system/build.prop is the *platform* name (`ossi`, `missi`). The phone is
named on /odm and /vendor instead: ro.vendor.oplus.market.name on ColorOS,
ro.product.vendor.marketname on HyperOS, etc. Read those first.
"""
import sys, os, json, re, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cg

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "..", "data", "builds.json")
OUT = os.path.join(HERE, "..", "data", "identity.json")
PROGRESS = os.path.join(HERE, "..", "data", "identity.partial.jsonl")

PROPS = ["odm/build.prop", "vendor/build.prop", "my_product/build.prop",
         "system/system/build.prop", "product/etc/build.prop",
         "system_ext/etc/build.prop", "my_stock/build.prop"]

MARKET = ("ro.vendor.oplus.market.name", "ro.oppo.market.name",
          "ro.vendor.product.market.name", "ro.product.vendor.marketname",
          "ro.product.marketname", "ro.config.marketing_name",
          "ro.vendor.oplus.market.name.", "ro.product.odm.marketname")


def parse(body):
    out = {}
    for line in body.splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        k, _, v = line.partition("=")
        out[k] = v
    return out


def identity(vendor, repo, ref, android):
    market, model, release, sdk, brand, device = "", "", "", "", "", ""
    for p in PROPS:
        try:
            st, body, done, ln = cg.plain(vendor, repo, p, ref)
        except Exception:
            continue
        if st != 200 or "=" not in body:
            continue
        pr = parse(body)
        if not market:
            for k in MARKET:
                v = pr.get(k, "").strip()
                if v and v.lower() not in ("", "unknown"):
                    market = v
                    break
        cand = (pr.get("ro.product.model") or pr.get("ro.product.vendor.model")
                or pr.get("ro.product.odm.model") or pr.get("ro.product.device") or "")
        if cand and (not model or len(cand) > len(model)) and cand.lower() not in (
                "ossi", "missi", "mainline", "generic", "qssi", "miproduct"):
            model = cand
        release = release or pr.get("ro.build.version.release", "")
        sdk = sdk or pr.get("ro.build.version.sdk", "")
        brand = brand or (pr.get("ro.product.brand") or pr.get("ro.product.vendor.brand") or "")
        device = device or (pr.get("ro.product.device") or pr.get("ro.product.vendor.device") or "")
    return {"market": market, "model": model, "release": release or str(android),
            "sdk": sdk, "brand": brand, "device": device}


def one(job):
    vendor, repo, rec = job
    try:
        ident = identity(vendor, repo, rec["ref"], rec["android"])
    except Exception as e:
        ident = {"market": "", "model": "", "error": str(e)}
    return vendor, repo, {**rec, **ident}


def load_progress():
    done = {}
    if os.path.exists(PROGRESS):
        for line in open(PROGRESS):
            try:
                v, r, rec = json.loads(line)
            except Exception:
                continue
            done.setdefault(v, {})[r] = rec
    return done


def main():
    builds = json.load(open(IN))
    done = load_progress()
    jobs = [(v, r, rec) for v, rs in builds.items() for r, rec in rs.items()
            if rec.get("android") and rec["android"] >= 13 and rec.get("ref")
            and r not in done.get(v, {})]
    print("todo", len(jobs), flush=True)
    with cf.ThreadPoolExecutor(6) as ex, open(PROGRESS, "a") as fh:
        for i, (v, r, rec) in enumerate(ex.map(one, jobs), 1):
            fh.write(json.dumps([v, r, rec]) + "\n")
            if i % 50 == 0:
                fh.flush()
                print(f"  {i}/{len(jobs)}", flush=True)
    done = load_progress()
    json.dump(done, open(OUT, "w"), indent=1)
    print("devices", sum(len(v) for v in done.values()),
          "named", sum(1 for v in done.values() for r in v.values()
                       if r.get("market") or r.get("model")))


if __name__ == "__main__":
    main()
