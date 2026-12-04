"""Stage 3: identity of each Android 13+ dump (model, manufacturer, Android version).

ro.product.model is the tier signal: the dump repos are codenames, and codenames
alone cannot tell a Galaxy A05 from an S23. Progress is appended to a JSONL so a
re-run only fetches what is still missing.
"""
import sys, os, json, re, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import cg

HERE = os.path.dirname(os.path.abspath(__file__))
IN = os.path.join(HERE, "..", "data", "builds.json")
OUT = os.path.join(HERE, "..", "data", "devices.json")
PROGRESS = os.path.join(HERE, "..", "data", "devices.partial.jsonl")

PROP_PATHS = ["system/system/build.prop", "system/build.prop", "vendor/build.prop",
              "product/etc/build.prop", "system_ext/etc/build.prop"]

KEY_RE = re.compile(r"^ro\.(product\.[a-z_]*\.)?(model|manufacturer|brand|device|"
                    r"marketname)|^ro\.build\.version\.(release|sdk)$|"
                    r"^ro\.build\.flavor$|market\.name$")
PREF = ["ro.product.model", "ro.product.system.model", "ro.product.vendor.model",
        "ro.product.odm.model", "ro.product.product.model"]


def read_props(vendor, repo, ref):
    for p in PROP_PATHS:
        try:
            st, body, done, ln = cg.plain(vendor, repo, p, ref)
        except Exception:
            continue
        if st != 200 or ".model=" not in body:
            continue
        props = {}
        for line in body.splitlines():
            if "=" not in line or line.lstrip().startswith("#"):
                continue
            k, _, v = line.partition("=")
            if KEY_RE.search(k):
                props[k] = v.strip()
        if any(k.endswith(".model") or k == "ro.product.model" for k in props):
            props["_path"] = p
            return props
    return {}


TIERS = [
    (r"sm-a0[0-9]|sm-a1[0-9]|sm-a2[0-9]|sm-m0[0-9]|sm-m1[0-9]|sm-f1[0-5]", "low"),
    (r"sm-a[3-7][0-9]|sm-m[2-7][0-9]|sm-e[0-9]|sm-g[0-9]", "mid"),
    (r"sm-s[0-9]|sm-n[0-9]|sm-f[7-9]|sm-g9", "high"),
    (r"redmi a[0-9]|redmi 9|redmi 10a|redmi 12c|poco c[0-9]|^23[0-9]{5}", "low"),
    (r"redmi note|poco x|poco m|redmi 1[0-9]", "mid"),
    (r"mi 1[0-9]|mi 2[0-9]|xiaomi 1[0-9]|poco f|redmi k", "high"),
    (r"cph1[0-9]|cph2[0-1][0-9]|rmx3[5-9]|oneplus nord n[0-9]", "low"),
    (r"cph2[2-9][0-9]|rmx3[0-4]|nord [2-9]|reno", "mid"),
    (r"find x|oneplus 1[0-9]|rmx5|oppo find", "high"),
    (r"^v2[0-3][0-9][0-9]|vivo y|iqoo z", "low"),
    (r"^v2[4-9][0-9][0-9]|iqoo neo|vivo t[0-9]", "mid"),
    (r"iqoo 1[0-9]|vivo x[0-9]", "high"),
    (r"honor x[0-9]|honor 8", "low"),
    (r"honor [5-9][0-9]|nov[a] [0-9]{1,2}", "mid"),
    (r"mate [0-9]{2}|p[0-9]{2} pro|honor magic|mate x", "high"),
    (r"moto e|moto g[0-9]{1,2}$", "low"),
    (r"moto g[0-9]{2}|edge [0-9]{2} (lite|fusion)", "mid"),
    (r"edge [0-9]{2} (pro|ultra)|razr", "high"),
]


def tier(model, market):
    s = (model or "").lower() + " " + (market or "").lower()
    for pat, t in TIERS:
        if re.search(pat, s):
            return t
    return ""


def one(job):
    vendor, repo, rec = job
    props = read_props(vendor, repo, rec["ref"])
    model = next((props[k] for k in PREF if props.get(k)), "")
    if not model:
        model = next((v for k, v in props.items() if k.endswith(".model")), "")
    market = (props.get("ro.vendor.oplus.market.name") or props.get("ro.oppo.market.name")
              or next((v for k, v in props.items() if k.endswith("market.name")), "")
              or next((v for k, v in props.items() if "marketname" in k), ""))
    return vendor, repo, {**rec, "model": model, "market": market,
                          "maker": next((v for k, v in props.items()
                                         if k.endswith("manufacturer")), ""),
                          "brand": next((v for k, v in props.items()
                                         if k.endswith(".brand")), ""),
                          "release": props.get("ro.build.version.release", ""),
                          "sdk": props.get("ro.build.version.sdk", ""),
                          "props_path": props.get("_path", ""),
                          "tier": tier(model, market)}


def load_progress():
    done = {}
    if os.path.exists(PROGRESS):
        for line in open(PROGRESS):
            try:
                vendor, repo, rec = json.loads(line)
            except Exception:
                continue
            done.setdefault(vendor, {})[repo] = rec
    return done


def main():
    builds = json.load(open(IN))
    done = load_progress()
    jobs = [(v, r, rec) for v, rs in builds.items() for r, rec in rs.items()
            if rec.get("android") and rec["android"] >= 13 and rec.get("ref")
            and r not in done.get(v, {})]
    print("todo", len(jobs), "already", sum(len(v) for v in done.values()), flush=True)
    with cf.ThreadPoolExecutor(6) as ex, open(PROGRESS, "a") as fh:
        for i, (vendor, repo, rec) in enumerate(ex.map(one, jobs), 1):
            fh.write(json.dumps([vendor, repo, rec]) + "\n")
            if i % 50 == 0:
                fh.flush()
                print(f"  {i}/{len(jobs)}", flush=True)
    done = load_progress()
    json.dump(done, open(OUT, "w"), indent=1)
    print("devices", sum(len(v) for v in done.values()),
          "with model", sum(1 for v in done.values() for r in v.values() if r.get("model")))


if __name__ == "__main__":
    main()
