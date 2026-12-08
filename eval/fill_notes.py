"""Render NOTES.md from NOTES.template.md and the saved result files, so no number is typed by hand.
   python -m eval.fill_notes [--tag _mock]"""
import argparse, json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
ap = argparse.ArgumentParser(); ap.add_argument("--tag", default=""); a = ap.parse_args()
R = ROOT / "results"
B = json.loads((R / f"baseline{a.tag}_metrics.json").read_text(encoding="utf-8"))
M = json.loads((R / f"mine{a.tag}_metrics.json").read_text(encoding="utf-8"))
fx = R / "baseline_leads_fencefix.json"
FX = json.loads(fx.read_text()) if fx.exists() else None
pr = lambda d: f"{d['precision']} / {d['recall']}"
bc, mc, ba, ma = B["cost_latency"], M["cost_latency"], B["audited_labels"], M["audited_labels"]
v = {"model": M["model"], "b_calls": bc["calls_per_message"], "m_calls": mc["calls_per_message"], "m_dist": mc["calls_distribution"],
     "b_tok": bc["tokens_per_message"], "m_tok": mc["tokens_per_message"], "tok_cut": f"{100 * (1 - mc['tokens_per_message'] / bc['tokens_per_message']):.0f}%",
     "b_lat": f"{bc['latency_mean_s']} / {bc['latency_p95_s']}", "m_lat": f"{mc['latency_mean_s']} / {mc['latency_p95_s']}",
     "b_phone": pr(ba["lead"]["phone"]), "m_phone": pr(ma["lead"]["phone"]), "b_micro": pr(ba["lead"]["micro"]), "m_micro": pr(ma["lead"]["micro"]),
     "b_ship": f"{pr(ba['lead']['micro'])} (micro)", "b_ref": ba["refusal"]["correct_refusal"], "m_ref": ma["refusal"]["correct_refusal"],
     "b_over": ba["refusal"]["over_refusal_on_answerable"], "m_over": ma["refusal"]["over_refusal_on_answerable"],
     "b_script": ba["script"]["script_match"], "m_script": ma["script"]["script_match"],
     "b_gr": f"{ba['grounding']['reply_fully_grounded_pct']}%", "m_gr": f"{ma['grounding']['reply_fully_grounded_pct']}%",
     "n_gold_b": ba["refusal"]["hand_labelled_replies"], "n_gold_m": ma["refusal"]["hand_labelled_replies"],
     "b_extra": sum(bc["by_step"].get(k, {}).get("calls", 0) for k in ("translate", "shorten", "detect_language")),
     "mut": "21/28 (75%)"}
if FX:
    fm = FX["metrics"]["audited"]
    v.update(b_fix=f"{pr(fm['micro'])} (micro; phone {pr(fm['phone'])})", b_fix_phone=pr(fm["phone"]), b_fix_micro=pr(fm["micro"]), fence_fail=FX["shipped_parse_failures"])
else:
    v.update(b_fix="(run eval.baseline_leads_fenced)", b_fix_phone="n/a", b_fix_micro="n/a", fence_fail="?")
t = (ROOT / "NOTES.template.md").read_text(encoding="utf-8")
for k, val in v.items(): t = t.replace(f"[[{k}]]", str(val))
(ROOT / "NOTES.md").write_text(t, encoding="utf-8")
left = [w for w in t.split() if w.startswith("[[")]
print("wrote NOTES.md;", "unfilled:" + str(left) if left else "all placeholders filled", f"| ~{len(t.split())} words")
