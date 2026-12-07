"""Deterministic groundedness check: every checkable fact in a reply must appear in the context.

Checkable facts: numbers/amounts/percentages, clock times, branch names. A number also counts as
supported if it is the sum of two numbers in the context (plan price + branch surcharge).
It does NOT catch invented prose claims ("we have a creche") -- that is what the optional LLM
judge is for. eval/mutation_test.py measures what this checker can and cannot catch.
"""
from __future__ import annotations
import itertools, re, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from engine.leads import find_branches
from engine.text import ascii_digits

_TIME = re.compile(r"(?<!\d)(\d{1,2}):(\d{2})(?!\d)")
_NUM = re.compile(r"(?<![\d:])\d[\d,]*(?:\.\d+)?(?![\d:])")
_WORDNUM = {"one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9, "ten": 10,
            "ek": 1, "dui": 2, "teen": 3, "char": 4, "panch": 5, "paanch": 5, "chha": 6, "sat": 7, "aath": 8, "nau": 9, "das": 10,
            "एक": 1, "दुई": 2, "तीन": 3, "चार": 4, "पाँच": 5, "छ": 6, "सात": 7, "आठ": 8, "नौ": 9, "दश": 10}


def _times(t):
    return {(int(h), int(m)) for h, m in _TIME.findall(t)}


def _nums(t):
    t = _TIME.sub(" ", t)
    out = set()
    for x in _NUM.findall(t):
        try:
            out.add(float(x.replace(",", "")))
        except ValueError:
            pass
    return out


def _wordnums(t):
    return {_WORDNUM[w] for w in re.findall(r"[\u0900-\u0963]+|[A-Za-z]+", t.lower()) if w in _WORDNUM}


def facts(reply: str):
    r = ascii_digits(reply)
    return {"times": _times(r), "nums": _nums(r), "branches": find_branches(reply)}


_UNAMBIG = {"one", "two", "three", "four", "five", "six", "seven", "eight", "nine", "ten", "dui", "teen",
            "panch", "paanch", "aath", "nau", "das", "दुई", "तीन", "पाँच", "आठ", "नौ", "दश"}  # not chha/sat/char (also words)


def support(reply: str, context: str, allowed: str = "", check_branches: bool = True):
    """returns (n_facts, unsupported list, derived list). derived = supported only as a sum of two context numbers."""
    f, c = facts(reply), facts(context)
    ctx_nums = _nums(ascii_digits(allowed)) | c["nums"] | _nums(ascii_digits(context)) | {float(x) for x in _wordnums(context)}
    sums = {a + b for a, b in itertools.combinations(ctx_nums, 2)}
    bad, derived, n = [], [], 0
    for w in re.findall(r"[\u0900-\u0963]+|[A-Za-z]+", reply.lower()):
        if w in _UNAMBIG:
            n += 1
            if _WORDNUM[w] not in ctx_nums:
                bad.append(f"number-word {w}")
    for h, m in f["times"]:
        n += 1
        ok = any((h2, m) in c["times"] for h2 in {h, (h + 12) % 24, (h - 12) % 24})
        if not ok:
            bad.append(f"time {h}:{m:02d}")
    for x in f["nums"]:
        n += 1
        if x not in ctx_nums and x not in sums:
            bad.append(f"number {x:g}")
        elif x not in ctx_nums:
            derived.append(f"number {x:g}")
    for b in (f["branches"] if check_branches else ()):
        n += 1
        if b not in c["branches"]:
            bad.append(f"branch {b}")
    return n, bad, derived
