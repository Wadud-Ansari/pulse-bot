"""One thin provider wrapper that records every call per STEP (tokens in/out, latency)."""
from __future__ import annotations
import os, sys, time
from dataclasses import dataclass, field


@dataclass
class CallRecord:
    step: str
    model: str
    tokens_in: int
    tokens_out: int
    latency_s: float


@dataclass
class Recorder:
    calls: list = field(default_factory=list)


def approx_tokens(t: str) -> int:
    return max(1, len(t) // 4)


GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/openai/"
_last_call = [0.0]
SLEPT = [0.0]   # seconds spent waiting for rate limits; subtracted from latency so p95 is not polluted


def throttle(provider: str):
    """Free tiers allow only a few requests/min. Sleep OUTSIDE the timed section so latency stays honest."""
    if provider != "gemini":
        return
    gap = 60.0 / float(os.environ.get("GEMINI_RPM", "8"))
    wait = _last_call[0] + gap - time.perf_counter()
    if wait > 0:
        time.sleep(wait); SLEPT[0] += wait


_NO_REASONING_PARAM = [False]


def gemini_create(client, **kw):
    """chat.completions.create with reasoning_effort=none (so hidden thinking tokens do not eat max_tokens or add cost).
    If the model rejects that parameter, drop it once and remember."""
    if not _NO_REASONING_PARAM[0]:
        kw["reasoning_effort"] = "none"
    try:
        return client.chat.completions.create(**kw)
    except Exception as e:  # noqa
        # Google wraps errors in a list the SDK cannot parse, so the message is empty: treat any 400 as "try without it"
        if "reasoning_effort" in kw and (getattr(e, "status_code", None) == 400 or "reasoning" in str(e).lower()):
            _NO_REASONING_PARAM[0] = True
            kw.pop("reasoning_effort", None)
            print("  [model rejected reasoning_effort; retrying without it]")
            return client.chat.completions.create(**kw)
        raise


def timed_retry(fn, provider: str = ""):
    """Run fn(); retry on rate limit / overload with backoff. Returns (result, seconds of the SUCCESSFUL attempt only)."""
    for attempt in range(7):
        throttle(provider)
        t0 = time.perf_counter()
        try:
            r = fn()
            _last_call[0] = time.perf_counter()
            return r, _last_call[0] - t0
        except Exception as e:  # noqa
            _last_call[0] = time.perf_counter()
            body = getattr(getattr(e, "response", None), "text", "") or ""
            msg = str(e) + " " + body
            if attempt < 6 and any(x in msg for x in ("429", "503", "RESOURCE_EXHAUSTED", "rate", "overloaded")):
                wait = min(70, 10 * 2 ** attempt)
                print(f"  [rate limited, waiting {wait}s]")
                time.sleep(wait); SLEPT[0] += wait
                continue
            if body:
                print("  [provider said]", body[:500])
            raise


class LLM:
    """provider: openai | anthropic | mock.  Default models are small/cheap on purpose."""
    DEFAULTS = {"openai": "gpt-4o-mini", "anthropic": "claude-haiku-5-5", "gemini": "gemini-3.5-flash-lite"}

    def __init__(self, provider: str | None = None, model: str | None = None, mock: bool = False):
        self.mock = mock
        if mock:
            self.provider, self.model = "mock", "mock"
            return
        provider = (provider or os.environ.get("PROVIDER") or
                    ("openai" if os.environ.get("OPENAI_API_KEY") else
                     "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else
                     "gemini" if os.environ.get("GEMINI_API_KEY") else "")).lower()
        if provider not in self.DEFAULTS:
            sys.exit("No provider: set OPENAI_API_KEY, ANTHROPIC_API_KEY or GEMINI_API_KEY (or use --mock).")
        self.provider = provider
        self.model = model or os.environ.get(f"{provider.upper()}_MODEL") or self.DEFAULTS[provider]
        if provider == "gemini":
            from openai import OpenAI; self._c = OpenAI(api_key=os.environ["GEMINI_API_KEY"], base_url=GEMINI_BASE)
        elif provider == "openai":
            from openai import OpenAI; self._c = OpenAI()
        else:
            import anthropic; self._c = anthropic.Anthropic()

    def complete(self, step: str, prompt: str, rec: Recorder, max_tokens: int = 260, temperature: float = 0.0) -> str:
        if self.mock:
            text = "[mock] " + prompt[-80:].replace("\n", " ")
            rec.calls.append(CallRecord(step, self.model, approx_tokens(prompt), approx_tokens(text), 0.0))
            return text
        if self.provider in ("openai", "gemini"):
            kw = dict(model=self.model, temperature=temperature, messages=[{"role": "user", "content": prompt}])
            if self.provider == "gemini":   # no hidden "thinking" tokens: they would eat max_tokens and add cost
                kw.update(max_tokens=max_tokens + 400)
                call = lambda: gemini_create(self._c, **dict(kw))
            else:
                kw.update(max_tokens=max_tokens)
                call = lambda: self._c.chat.completions.create(**kw)
            r, dt = timed_retry(call, self.provider)
            text = (r.choices[0].message.content or "").strip()
            tin, tout = r.usage.prompt_tokens, r.usage.completion_tokens
        else:
            r, dt = timed_retry(lambda: self._c.messages.create(model=self.model, max_tokens=max_tokens, temperature=temperature,
                                                                messages=[{"role": "user", "content": prompt}]))
            text = "".join(b.text for b in r.content if b.type == "text").strip()
            tin, tout = r.usage.input_tokens, r.usage.output_tokens
        rec.calls.append(CallRecord(step, self.model, tin, tout, dt))
        return text
