"""Fairness check for the baseline's lead numbers. Runs ONLY the baseline's extraction prompt (60 calls).
The baseline does json.loads(raw) with no guard: if the model wraps its JSON in a ```json fence the parse fails and the
turn gets NO lead fields. This script (1) counts how often that happens, (2) scores the baseline extractor again with
the fence stripped, so the lead comparison is not inflated by a formatting accident.
   python -m eval.baseline_leads_fenced --provider gemini --model gemini-3.5-flash-lite"""
import argparse, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import baseline
from eval import metrics as M
from eval.baseline_adapter import BaselineSystem

ap = argparse.ArgumentParser(); ap.add_argument("--provider"); ap.add_argument("--model"); ap.add_argument("--mock", action="store_true")
a = ap.parse_args()
sysm = BaselineSystem(mock=a.mock, model=a.model, provider=a.provider)
rows = [json.loads(l) for l in open(ROOT / "conversations.jsonl", encoding="utf-8")]
outs, shipped_fail, fenced = {}, 0, 0
for r in rows:
    conv = baseline.Conversation(history=list(r["history"]))
    raw = sysm.p.complete(baseline.EXTRACT_PROMPT % (baseline.format_history(conv.history), r["message"]), baseline.Usage(), 0.7)
    try: json.loads(raw)
    except Exception: shipped_fail += 1
    clean = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip())
    fenced += clean != raw.strip()
    try: f = json.loads(clean)
    except Exception: f = {}
    outs[r["id"]] = {"lead_fields": {k: f.get(k) or None for k in ("name", "phone", "preferred_branch")}}
    print(r["id"], end="\r")
print(f"\njson.loads failed as shipped on {shipped_fail}/{len(rows)} replies; {fenced} were wrapped in a code fence")
res = {lbl: M.lead_metrics(M.load_labels(aud), outs) for lbl, aud in (("original", False), ("audited", True))}
for lbl, m in res.items():
    print(lbl, {k: (v["precision"], v["recall"]) for k, v in m.items()})
(ROOT / "results/baseline_leads_fencefix.json").write_text(json.dumps({"model": sysm.model, "shipped_parse_failures": shipped_fail, "metrics": res}, indent=2), encoding="utf-8")
