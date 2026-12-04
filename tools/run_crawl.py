"""Run the crawl over every selected device, one JSONL line per device."""
import sys, os, json, concurrent.futures as cf
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import probe

HERE = os.path.dirname(os.path.abspath(__file__))
SEL = os.path.join(HERE, "..", "data", "selection.json")
OUT = os.path.join(HERE, "..", "data", "findings.jsonl")


def main():
    sel = json.load(open(SEL))
    only = sys.argv[1:] or None
    jobs = [(d, f["id"]) for f in sel for d in f["devices"]
            if not only or f["id"] in only]
    done = set()
    if os.path.exists(OUT):
        for line in open(OUT):
            try:
                r = json.loads(line)
            except Exception:
                continue
            done.add((r["family"], r["device"]["vendor"], r["device"]["repo"]))
    todo = [j for j in jobs if (j[1], j[0]["vendor"], j[0]["repo"]) not in done]
    print(f"devices {len(jobs)} todo {len(todo)}", flush=True)
    with open(OUT, "a") as fh, cf.ThreadPoolExecutor(3) as ex:
        futs = {ex.submit(probe.crawl, d, f): (d, f) for d, f in todo}
        for i, fut in enumerate(cf.as_completed(futs), 1):
            d, f = futs[fut]
            try:
                rec = fut.result()
            except Exception as e:
                rec = {"family": f, "device": d, "rows": [], "error": str(e)}
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            print(f"  {i}/{len(todo)} {f} {d['repo']} rows={len(rec['rows'])} "
                  f"err={rec.get('error', '')}", flush=True)


if __name__ == "__main__":
    main()
