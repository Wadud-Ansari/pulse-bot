"""Retrieval-only eval (no provider calls). doc hit@k against kb_doc_ids, sliced by language mode."""
import json, sys
from pathlib import Path
from collections import defaultdict
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine.retrieve import Index

def run(path="conversations.jsonl", k=4, verbose=False):
    idx = Index(); stats = defaultdict(lambda: [0, 0]); misses = []
    for l in open(ROOT / path, encoding="utf-8"):
        r = json.loads(l)
        if not r["kb_doc_ids"]:
            continue
        got = [c.doc for _, c in idx.search(r["message"], k)]
        hit = any(d in got for d in r["kb_doc_ids"])
        for key in ("all", r["lang_mode"]):
            stats[key][0] += hit; stats[key][1] += 1
        if not hit: misses.append((r["id"], r["message"][:50], r["kb_doc_ids"], got))
    out = {k_: f"{h}/{n} = {h/n:.0%}" for k_, (h, n) in stats.items()}
    return out, misses

def baseline_hit(path="conversations.jsonl", k=5):
    import baseline
    kb = baseline.load_kb(); stats = defaultdict(lambda: [0, 0])
    for l in open(ROOT / path, encoding="utf-8"):
        r = json.loads(l)
        if not r["kb_doc_ids"]: continue
        got = [c.split("#")[0].lstrip("[") for c in baseline.retrieve(r["message"], kb, k)]
        for key in ("all", r["lang_mode"]):
            stats[key][0] += any(d in got for d in r["kb_doc_ids"]); stats[key][1] += 1
    return {k_: f"{h}/{n} = {h/n:.0%}" for k_, (h, n) in stats.items()}

if __name__ == "__main__":
    path = sys.argv[1] if len(sys.argv) > 1 else "conversations.jsonl"
    for k in (1, 2, 4):
        out, miss = run(path, k)
        print(f"hit@{k}", out)
    for m in run(path, 4)[1]: print("MISS", m)
    print("baseline keyword retrieval hit@5", baseline_hit(path, 5))
