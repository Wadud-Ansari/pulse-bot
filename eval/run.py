"""One command:   python -m eval.run --system both            (add --mock to run with no API key)

Writes results/<system>_outputs.jsonl, results/<system>_metrics.json and results/comparison.md.
Provider calls made BY THE EVAL (the optional --judge) are counted separately and never in the per-message budget.
"""
import argparse, json, os, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval import metrics as M


def run_system(system, rows):
    outs = {}
    for r in rows:
        outs[r["id"]] = system.handle(r["message"], r["history"])
        print(f"  {r['id']} calls={len(outs[r['id']]['steps'])} {outs[r['id']]['latency_s']:.2f}s", end="\r")
    print()
    return outs


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--system", choices=["baseline", "mine", "both"], default="both")
    ap.add_argument("--mock", action="store_true", help="no API key: placeholder replies; call counts are real, quality numbers for LLM-dependent steps are NOT")
    ap.add_argument("--provider"); ap.add_argument("--model", help="model for BOTH systems (fair comparison)")
    ap.add_argument("--baseline-model", help="override model for the baseline only (e.g. gpt-4o, as shipped)")
    ap.add_argument("--limit", type=int, default=0)
    ap.add_argument("--tag", default="", help="suffix for result files, e.g. _mock")
    a = ap.parse_args()
    rows = [json.loads(l) for l in open(ROOT / "conversations.jsonl", encoding="utf-8")]
    if a.limit: rows = rows[:a.limit]
    prices = dict(M.PRICES_PER_M)
    pf = ROOT / "results/prices.json"
    if pf.exists(): prices.update({k: tuple(v) for k, v in json.loads(pf.read_text()).items()})
    (ROOT / "results").mkdir(exist_ok=True)
    summary = {}
    for name in (["baseline", "mine"] if a.system == "both" else [a.system]):
        print(f"[{name}]")
        if name == "baseline":
            from eval.baseline_adapter import BaselineSystem
            sysm = BaselineSystem(mock=a.mock, model=a.baseline_model or a.model, provider=a.provider)
            model = sysm.model
        else:
            from engine.llm import LLM
            from engine.pipeline import Engine
            llm = LLM(provider=a.provider, model=a.model, mock=a.mock); sysm = Engine(llm); model = llm.model
        outs = run_system(sysm, rows)
        (ROOT / f"results/{name}{a.tag}_outputs.jsonl").write_text(
            "\n".join(json.dumps({"id": i, **o}, ensure_ascii=False) for i, o in outs.items()) + "\n", encoding="utf-8")
        res = {"system": name, "model": model, "mock": a.mock,
               "cost_latency": M.cost_latency_metrics(outs, prices),
               "original_labels": M.evaluate(outs, prices, audited=False),
               "audited_labels": M.evaluate(outs, prices, audited=True)}
        (ROOT / f"results/{name}{a.tag}_metrics.json").write_text(json.dumps(res, indent=2, ensure_ascii=False), encoding="utf-8")
        summary[name] = res
    from eval.report import write_comparison
    write_comparison(summary, ROOT / f"results/comparison{a.tag}.md")
    print(f"wrote results/comparison{a.tag}.md")


if __name__ == "__main__":
    main()
