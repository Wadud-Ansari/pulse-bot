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


class LLM:
    """provider: openai | anthropic | mock.  Default models are small/cheap on purpose."""
    DEFAULTS = {"openai": "gpt-4o-mini", "anthropic": "claude-haiku-5-5"}

    def __init__(self, provider: str | None = None, model: str | None = None, mock: bool = False):
        self.mock = mock
        if mock:
            self.provider, self.model = "mock", "mock"
            return
        provider = (provider or os.environ.get("PROVIDER") or
                    ("openai" if os.environ.get("OPENAI_API_KEY") else
                     "anthropic" if os.environ.get("ANTHROPIC_API_KEY") else "")).lower()
        if provider not in self.DEFAULTS:
            sys.exit("No provider: set OPENAI_API_KEY or ANTHROPIC_API_KEY (or use --mock).")
        self.provider = provider
        self.model = model or os.environ.get(f"{provider.upper()}_MODEL") or self.DEFAULTS[provider]
        if provider == "openai":
            from openai import OpenAI; self._c = OpenAI()
        else:
            import anthropic; self._c = anthropic.Anthropic()

    def complete(self, step: str, prompt: str, rec: Recorder, max_tokens: int = 260, temperature: float = 0.0) -> str:
        t0 = time.perf_counter()
        if self.mock:
            text = "[mock] " + prompt[-80:].replace("\n", " ")
            tin, tout = approx_tokens(prompt), approx_tokens(text)
        elif self.provider == "openai":
            r = self._c.chat.completions.create(model=self.model, temperature=temperature, max_tokens=max_tokens,
                                                messages=[{"role": "user", "content": prompt}])
            text = (r.choices[0].message.content or "").strip()
            tin, tout = r.usage.prompt_tokens, r.usage.completion_tokens
        else:
            r = self._c.messages.create(model=self.model, max_tokens=max_tokens, temperature=temperature,
                                        messages=[{"role": "user", "content": prompt}])
            text = "".join(b.text for b in r.content if b.type == "text").strip()
            tin, tout = r.usage.input_tokens, r.usage.output_tokens
        rec.calls.append(CallRecord(step, self.model, tin, tout, time.perf_counter() - t0))
        return text
