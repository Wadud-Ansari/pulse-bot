"""Recompute metrics and the comparison table from SAVED outputs. Zero provider calls.
Use it after changing prices (results/prices.json), label fixes or the metric code.
   python -m eval.recompute [--tag _mock]"""
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval import metrics as M
from eval.report import write_comparison

ap = argparse.ArgumentParser(); ap.add_argument("--tag", default=""); a = ap.parse_args()
prices = dict(M.PRICES_PER_M)
pf = ROOT / "results/prices.json"
if pf.exists():
    prices.update({k: tuple(v) for k, v in json.loads(pf.read_text()).items()})
summary = {}
for name in ("baseline", "mine"):
    mp, op = ROOT / f"results/{name}{a.tag}_metrics.json", ROOT / f"results/{name}{a.tag}_outputs.jsonl"
    if not op.exists(): continue
    old = json.loads(mp.read_text(encoding="utf-8")) if mp.exists() else {"model": "?", "mock": False}
    outs = {}
    for l in op.read_text(encoding="utf-8").splitlines():
        if l.strip():
            o = json.loads(l); outs[o["id"]] = o
    res = {"system": name, "model": old["model"], "mock": old["mock"], "cost_latency": M.cost_latency_metrics(outs, prices),
           "original_labels": M.evaluate(outs, prices, False, name), "audited_labels": M.evaluate(outs, prices, True, name)}
    mp.write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8"); summary[name] = res
write_comparison(summary, ROOT / f"results/comparison{a.tag}.md")
for n, r in summary.items():
    print(n, "over-refused:", r["audited_labels"]["refusal"]["over_refused_ids"],
          "| ungrounded (fabricated):", r["audited_labels"]["grounding"]["unsupported_not_in_KB (fabricated)"],
          "| (retrieval gap):", r["audited_labels"]["grounding"]["unsupported_in_context_but_in_KB (retrieval gap)"])
print("wrote results/comparison%s.md" % a.tag)
