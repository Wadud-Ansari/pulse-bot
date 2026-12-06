def _f(x): return "n/a" if x is None else x

def write_comparison(summary, path):
    names = list(summary)
    L = ["# Eval comparison", ""]
    for n in names:
        s = summary[n]; L.append(f"- **{n}**: model `{s['model']}`" + ("  (**MOCK RUN**: placeholder replies; LLM-dependent quality numbers are meaningless)" if s["mock"] else ""))
    def row(label, fn):
        return f"| {label} | " + " | ".join(str(_f(fn(summary[n]))) for n in names) + " |"
    hdr = "| metric | " + " | ".join(names) + " |\n|---|" + "---|" * len(names)
    L += ["", "## Cost and latency", hdr]
    cl = lambda k: (lambda s: s["cost_latency"][k])
    for lab, k in [("provider calls / message (budget <= 2.0)", "calls_per_message"), ("calls distribution", "calls_distribution"),
                   ("latency mean (s)", "latency_mean_s"), ("latency p95 (s)", "latency_p95_s"),
                   ("tokens / message", "tokens_per_message"), ("tokens total", "tokens_total"),
                   ("cost USD / message", "cost_usd_per_message"), ("cost USD total", "cost_usd_total")]:
        L.append(row(lab, cl(k)))
    for lbl in ("original_labels", "audited_labels"):
        L += ["", f"## Quality ({lbl.replace('_', ' ')})", hdr]
        g = lambda f: (lambda s: f(s[lbl]))
        for fld in ("name", "phone", "preferred_branch"):
            L.append(row(f"lead {fld} precision / recall", g(lambda m, fld=fld: f"{m['lead'][fld]['precision']} / {m['lead'][fld]['recall']}")))
        L.append(row("lead micro precision / recall", g(lambda m: f"{m['lead']['micro']['precision']} / {m['lead']['micro']['recall']}")))
        L.append(row("correct refusal (KB cannot answer)", g(lambda m: m["refusal"]["correct_refusal"])))
        L.append(row("over-refusal on answerable", g(lambda m: m["refusal"]["over_refusal_on_answerable"])))
        L.append(row("refused when no question asked", g(lambda m: m["refusal"]["refused_on_no_question"])))
        L.append(row("script match", g(lambda m: m["script"]["script_match"])))
        L.append(row("replies with all facts grounded %", g(lambda m: m["grounding"]["reply_fully_grounded_pct"])))
        L.append(row("fact-level support %", g(lambda m: m["grounding"]["fact_support_pct"])))
    L += ["", "## Per-step cost (calls / tokens in / tokens out / USD)"]
    for n in names:
        L.append(f"**{n}**")
        for st, v in summary[n]["cost_latency"]["by_step"].items():
            L.append(f"- {st}: {v['calls']} calls, {v['tokens_in']} in, {v['tokens_out']} out, usd={_f(v['usd'])}")
        L.append("")
    open(path, "w", encoding="utf-8").write("\n".join(L))
