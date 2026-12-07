"""All metrics in one place. Pure functions over (labels, outputs); no provider calls."""
from __future__ import annotations
import json, math, re, statistics, sys
from collections import defaultdict
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from engine.text import dominant_script
from eval.grounding import support
from engine.templates import ASK, CONTACT, T

_FIXED = sorted({v for d in list(ASK.values()) + list(CONTACT and [CONTACT]) + list(T.values()) for v in d.values()}, key=len, reverse=True)


def model_text(reply):
    """Strip the engine's own fixed sentences (capture questions, contact line): groundedness judges only model-written text."""
    for f in _FIXED:
        reply = reply.replace(f, " ")
    return reply


FIELDS = ("name", "phone", "preferred_branch")
PRICES_PER_M = {  # USD per 1M tokens (in, out). VERIFY against your provider's price page; override in results/prices.json
    "gpt-4o": (2.50, 10.00), "gpt-4o-mini": (0.15, 0.60),
}
REFUSAL = re.compile(
    r"don'?t have (that|any|the|this)|do not have (that|any|the|this)|don'?t know|do not know|no information|not (mentioned|specified|provided|sure)|"
    r"unable to|(cannot|can'?t) (confirm|provide|help|share|access|see|find)|i'?m not able|sorry|"
    r"जानकारी (उपलब्ध )?छैन|थाहा छैन|सक्दिनँ|सक्दैन|माफ गर्नुहोस्|jankari (chhaina|chaina|nai chhaina)|thaha (chhaina|chaina)|sakdina|maaf garnuhos", re.I)


def load_labels(audited: bool):
    rows = [json.loads(l) for l in open(ROOT / "conversations.jsonl", encoding="utf-8")]
    if audited:
        fixes = json.loads((ROOT / "eval/label_fixes.json").read_text(encoding="utf-8"))
        for r in rows:
            r.update({k: v for k, v in fixes.get(r["id"], {}).items() if k != "why"})
    return {r["id"]: r for r in rows}


def pct(x, n):
    return round(100 * x / n, 1) if n else None


def lead_metrics(labels, outs):
    res = {}
    tot = [0, 0, 0]
    for f in FIELDS:
        tp = fp = fn = 0
        for i, o in outs.items():
            exp, got = labels[i]["expected_lead_fields"][f], (o["lead_fields"] or {}).get(f)
            if got and exp and str(got).strip() == exp: tp += 1
            elif got and exp: fp += 1; fn += 1       # wrong value: counts against both
            elif got and not exp: fp += 1
            elif exp and not got: fn += 1
        res[f] = {"precision": pct(tp, tp + fp), "recall": pct(tp, tp + fn), "tp": tp, "fp": fp, "fn": fn}
        tot = [tot[0] + tp, tot[1] + fp, tot[2] + fn]
    res["micro"] = {"precision": pct(tot[0], tot[0] + tot[1]), "recall": pct(tot[0], tot[0] + tot[2])}
    return res


GOLD_PATH = ROOT / "eval/refusal_gold.json"   # hand labels: {"baseline": {"c012": true, ...}, "mine": {...}}; true = reply says it cannot answer
_GOLD = {}


def load_gold():
    global _GOLD
    _GOLD = json.loads(GOLD_PATH.read_text(encoding="utf-8")) if GOLD_PATH.exists() else {}


def is_refusal(reply, system="", id_=""):
    """Hand label if one exists for (system, id); otherwise the phrase list (a lower bound: it misses refusals phrased in new ways)."""
    g = _GOLD.get(system, {})
    if id_ in g:
        return bool(g[id_])
    return bool(REFUSAL.search(reply or ""))


def refusal_metrics(labels, outs, system=""):
    load_gold()
    gap = [i for i in outs if labels[i]["kb_answerable"] is False]
    ans = [i for i in outs if labels[i]["kb_answerable"] is True]
    nul = [i for i in outs if labels[i]["kb_answerable"] is None]
    ok = sum(is_refusal(outs[i]["reply"], system, i) for i in gap)
    over = sum(is_refusal(outs[i]["reply"], system, i) for i in ans)
    nul_ref = sum(is_refusal(outs[i]["reply"], system, i) for i in nul)
    n_gold = sum(1 for i in outs if i in _GOLD.get(system, {}))
    return {"hand_labelled_replies": n_gold, "correct_refusal": f"{ok}/{len(gap)}", "correct_refusal_pct": pct(ok, len(gap)),
            "over_refusal_on_answerable": f"{over}/{len(ans)}", "refused_on_no_question": f"{nul_ref}/{len(nul)}",
            "missed_refusals": [i for i in gap if not is_refusal(outs[i]["reply"], system, i)],
            "over_refused_ids": [i for i in ans if is_refusal(outs[i]["reply"], system, i)]}


def script_metrics(labels, outs):
    ok = strict = n = 0
    bad = []
    for i, o in outs.items():
        exp = labels[i]["expected_reply_script"]; got = dominant_script(o["reply"]); n += 1
        match = exp == "either" or got == exp
        ok += match
        if not match: bad.append(i)
    return {"script_match": f"{ok}/{n}", "script_match_pct": pct(ok, n), "mismatches": bad}


def grounding_metrics(labels, outs, kbtext, system=""):
    """Among replies that are not refusals and contain >=1 checkable fact."""
    strict_ok = fact_ok = fact_n = replies = 0
    fabricated, ctx_gap = [], []
    for i, o in outs.items():
        if is_refusal(o["reply"], system, i) or labels[i]["kb_answerable"] is None:
            continue
        ctx = "\n".join(c["text"] for c in o["retrieved"])
        n, bad, _ = support(model_text(o["reply"]), ctx, allowed=labels[i]["message"], check_branches=False)
        if n == 0: continue
        replies += 1; fact_n += n; fact_ok += n - len(bad); strict_ok += (not bad)
        if bad:
            _, bad_kb, _ = support(model_text(o["reply"]), kbtext, allowed=labels[i]["message"], check_branches=False)
            (fabricated if bad_kb else ctx_gap).append((i, bad))
    return {"replies_with_checkable_facts": replies, "reply_fully_grounded_pct": pct(strict_ok, replies),
            "fact_support_pct": pct(fact_ok, fact_n),
            "unsupported_not_in_KB (fabricated)": fabricated, "unsupported_in_context_but_in_KB (retrieval gap)": ctx_gap}


def p95(xs):
    xs = sorted(xs); return xs[max(0, math.ceil(0.95 * len(xs)) - 1)]


def cost_usd(step_rows, prices):
    tot = 0.0
    for s in step_rows:
        pr = prices.get(s["model"])
        if not pr: return None
        tot += s["tokens_in"] * pr[0] / 1e6 + s["tokens_out"] * pr[1] / 1e6
    return tot


def cost_latency_metrics(outs, prices):
    n = len(outs)
    calls = [len(o["steps"]) for o in outs.values()]
    lat = [o["latency_s"] for o in outs.values()]
    by = defaultdict(lambda: {"calls": 0, "tokens_in": 0, "tokens_out": 0, "latency_s": 0.0, "usd": 0.0, "priced": True})
    for o in outs.values():
        for s in o["steps"]:
            b = by[s["step"]]; b["calls"] += 1; b["tokens_in"] += s["tokens_in"]; b["tokens_out"] += s["tokens_out"]
            b["latency_s"] += s["latency_s"]
            pr = prices.get(s["model"])
            if pr: b["usd"] += s["tokens_in"] * pr[0] / 1e6 + s["tokens_out"] * pr[1] / 1e6
            else: b["priced"] = False
    all_steps = [s for o in outs.values() for s in o["steps"]]
    total = cost_usd(all_steps, prices)
    dist = defaultdict(int)
    for c in calls: dist[c] += 1
    return {"messages": n, "calls_total": sum(calls), "calls_per_message": round(sum(calls) / n, 3),
            "calls_distribution": dict(sorted(dist.items())), "latency_mean_s": round(statistics.mean(lat), 3),
            "latency_p95_s": round(p95(lat), 3),
            "tokens_total": sum(s["tokens_in"] + s["tokens_out"] for s in all_steps),
            "tokens_per_message": round(sum(s["tokens_in"] + s["tokens_out"] for s in all_steps) / n, 1),
            "cost_usd_total": None if total is None else round(total, 5),
            "cost_usd_per_message": None if total is None else round(total / n, 6),
            "by_step": {k: {**v, "latency_s": round(v["latency_s"], 3), "usd": round(v["usd"], 6) if v["priced"] else None}
                        for k, v in by.items()}}


def retrieval_hit(labels, outs, k=5):
    hit = n = 0
    for i, o in outs.items():
        docs = labels[i]["kb_doc_ids"]
        if not docs or not o["retrieved"] or not o["retrieved"][0].get("doc"): continue
        n += 1; hit += any(c["doc"] in docs for c in o["retrieved"][:k])
    return {"hit": f"{hit}/{n}"} if n else None


def evaluate(outs, prices, audited, system=""):
    labels = load_labels(audited)
    outs = {i: o for i, o in outs.items()}
    kb = "\n".join(p.read_text(encoding="utf-8") for p in (ROOT / "kb").glob("*.md"))
    return {"labels": "audited" if audited else "original", "lead": lead_metrics(labels, outs),
            "refusal": refusal_metrics(labels, outs, system), "script": script_metrics(labels, outs),
            "grounding": grounding_metrics(labels, outs, kb, system)}
