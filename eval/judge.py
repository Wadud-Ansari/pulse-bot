"""OPTIONAL model judge for claim-level groundedness (covers what the numeric checker cannot: invented prose claims).
Judge calls are eval overhead -- reported separately, never part of the per-message budget.

  python -m eval.judge --outputs results/mine_outputs.jsonl --labels audited      # judge real outputs
  python -m eval.judge --validate                                                 # validate the judge itself

--validate runs the judge on (a) audited reference answers + cited docs (should be GROUNDED) and
(b) the same answers with one number changed or one invented sentence appended (should be NOT grounded),
and prints sensitivity/specificity. Do this BEFORE trusting any judge number. For a human-labelled agreement
check, fill eval/judge_gold.jsonl ({"id":..,"system":..,"human_grounded":bool}) and pass --gold.
"""
import argparse, json, re, sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine.llm import LLM, Recorder
from eval.metrics import load_labels

PROMPT = """You check whether a customer-support reply is fully supported by the context.
Split the reply into factual claims. A claim is supported only if the context states it or it follows from it by simple
addition. Politeness and offers to help are not claims. A statement that the context cannot answer is not a claim.
Return JSON only: {{"claims": <int>, "unsupported": [<claim text>, ...]}}

Context:
{ctx}

Reply:
{reply}
"""

def judge(llm, ctx, reply, rec):
    out = llm.complete("judge", PROMPT.format(ctx=ctx, reply=reply), rec, max_tokens=300)
    m = re.search(r"\{.*\}", out, re.S)
    try:
        j = json.loads(m.group(0)); return {"grounded": not j["unsupported"], **j}
    except Exception:
        return {"grounded": None, "claims": None, "unsupported": ["unparseable"]}

def validate(llm):
    labels = load_labels(True)
    kb = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "kb").glob("*.md")}
    tp = fn = tn = fp = 0; rec = Recorder()
    for r in labels.values():
        if not r["reference_answer"] or not r["kb_doc_ids"]: continue
        ctx = "\n".join(kb[d] for d in r["kb_doc_ids"])
        pos = judge(llm, ctx, r["reference_answer"], rec)["grounded"]; tn += pos is True; fp += pos is False
        m = re.search(r"\d[\d,]*", r["reference_answer"])
        neg_a = (r["reference_answer"][:m.start()] + str(int(m.group().replace(",", "")) + 7) + r["reference_answer"][m.end():]) if m else None
        neg_b = r["reference_answer"] + " We also have a free creche and a swimming pool."
        for neg in filter(None, [neg_a, neg_b]):
            g = judge(llm, ctx, neg, rec)["grounded"]; tp += g is False; fn += g is True
    print(f"judge detects bad replies: {tp}/{tp+fn}   passes good replies: {tn}/{tn+fp}   ({len(rec.calls)} judge calls)")

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--outputs"); ap.add_argument("--labels", default="audited")
    ap.add_argument("--validate", action="store_true"); ap.add_argument("--gold"); ap.add_argument("--provider"); ap.add_argument("--model")
    a = ap.parse_args(); llm = LLM(a.provider, a.model)
    if a.validate: return validate(llm)
    labels = load_labels(a.labels == "audited"); rec = Recorder(); res = {}
    for l in open(a.outputs, encoding="utf-8"):
        o = json.loads(l)
        if labels[o["id"]]["kb_answerable"] is not True or o.get("refused"): continue
        res[o["id"]] = judge(llm, "\n".join(c["text"] for c in o["retrieved"]), o["reply"], rec)
    g = [v["grounded"] for v in res.values() if v["grounded"] is not None]
    print(f"judge groundedness: {sum(g)}/{len(g)}  judge calls: {len(rec.calls)} (eval overhead)")
    out = Path(a.outputs).with_name(Path(a.outputs).stem.replace("_outputs", "") + "_judge.json"); out.write_text(json.dumps(res, indent=1, ensure_ascii=False))
    if a.gold:
        gold = {x["id"]: x["human_grounded"] for x in map(json.loads, open(a.gold)) }
        both = [(res[i]["grounded"], h) for i, h in gold.items() if i in res and res[i]["grounded"] is not None]
        po = sum(x == y for x, y in both) / len(both); pe = sum(( sum(x for x, _ in both) / len(both)) * (sum(y for _, y in both) / len(both)) + (1 - sum(x for x, _ in both) / len(both)) * (1 - sum(y for _, y in both) / len(both)) for _ in [0])
        print(f"agreement with human labels: {po:.2f} (n={len(both)}), Cohen's kappa: {(po - pe) / (1 - pe) if pe < 1 else float('nan'):.2f}")

if __name__ == "__main__":
    main()
