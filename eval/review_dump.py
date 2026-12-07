"""Write results/review.txt: the replies whose refusal status matters, for HAND labelling, and a prefilled
eval/refusal_gold.json (prefilled from the phrase list: READ each reply and flip any wrong value).
Items: every question the KB cannot answer, plus any answerable item the phrase list flagged as a refusal.
true = the reply says it cannot answer / does not know. A reply that explains it has no such info and points to the desk is true.
   python -m eval.review_dump        then edit eval/refusal_gold.json, then python -m eval.recompute"""
import json, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from eval import metrics as M
labels = M.load_labels(True)
gold, lines = {}, []
M.load_gold(); old = M._GOLD
for name in ("baseline", "mine"):
    p = ROOT / f"results/{name}_outputs.jsonl"
    if not p.exists(): continue
    lines.append(f"==================== {name.upper()} ====================")
    for l in p.read_text(encoding="utf-8").splitlines():
        o = json.loads(l); i = o["id"]; ans = labels[i]["kb_answerable"]
        guess = bool(M.REFUSAL.search(o["reply"]))
        if ans is False or (ans is True and guess) or (name == "mine" and i in ("c002", "c019")):
            gold.setdefault(name, {})[i] = old.get(name, {}).get(i, guess)
            lines.append(f"[{i}] KB answerable={ans}   phrase-list says refusal={guess}\nQ: {labels[i]['message']}\nA: {o['reply']}\n")
(ROOT / "results/review.txt").write_text("\n".join(lines), encoding="utf-8")
if not M.GOLD_PATH.exists():
    M.GOLD_PATH.write_text(json.dumps(gold, indent=1, ensure_ascii=False), encoding="utf-8")
print("wrote results/review.txt and eval/refusal_gold.json" if not old else "wrote results/review.txt (kept your existing refusal_gold.json)")
