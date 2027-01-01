"""The model harness: picks a model for each task, falls back, and records every call."""

import json
import os
import re
import time
from dataclasses import asdict, dataclass

import httpx
import numpy as np

from . import offline
from .config import Config, Profile, split_ref


class ModelError(RuntimeError):
    """No model could do the task. The message says what to fix."""


@dataclass
class Call:
    """One request to one model."""

    role: str
    model: str
    ok: bool
    seconds: float
    input_tokens: int = 0
    output_tokens: int = 0
    cost_usd: float | None = 0.0
    error: str = ""
    first_token: float | None = None

    def dict(self) -> dict:
        return asdict(self)


ERRORS = (httpx.HTTPError, ModelError, ValueError, KeyError, IndexError, TypeError)
try:  # the Claude SDK is optional
    from anthropic import AnthropicError
    ERRORS = (*ERRORS, AnthropicError)
except ImportError:
    pass


class Router:
    """Runs a task on the right model of a profile."""

    def __init__(self, config: Config, profile: Profile, client: httpx.Client | None = None):
        self.config, self.profile = config, profile
        # One warm pool for every request: no new TLS handshake per question.
        self.http = client or httpx.Client(timeout=httpx.Timeout(120, connect=5), limits=httpx.Limits(max_keepalive_connections=20, keepalive_expiry=300))
        self._claude = None

    def _key(self, provider: str) -> str | None:
        env = self.config.providers[provider].get("api_key_env")
        return os.environ.get(env) if env else "not-needed"

    def ladder(self, role: str) -> list[str]:
        """Models for a role, without those that have no API key."""
        usable = [r for r in self.profile.ladders[role] if self._key(split_ref(r)[0])]
        if not usable:
            raise ModelError(
                f"profile {self.profile.name!r} has no usable model for {role!r}. "
                "Check API keys, or run: fitrecipe models"
            )
        return usable

    def ask(self, role: str, system: str, payload: dict, required: dict[str, type],
            trace: list[Call], step: int = 0, tokens: int = 0) -> dict:
        """Run one task. Starts at ladder[step]; on failure tries the others, stronger first."""
        ladder = self.ladder(role)
        step = min(step, len(ladder) - 1)
        for ref in ladder[step:] + ladder[:step][::-1]:
            call = Call(role, ref, False, 0.0)
            trace.append(call)
            start = time.perf_counter()
            try:
                result = self._complete(ref, role, system, payload, call, tokens)
                bad = [k for k, t in required.items() if not isinstance(result.get(k), t)]
                if bad:
                    raise ModelError(f"reply is missing or has the wrong type for: {bad}")
                call.ok = True
                return result
            except ERRORS as e:
                call.error = f"{type(e).__name__}: {e}"[:200]
            finally:
                call.seconds = round(time.perf_counter() - start, 4)
        raise ModelError(f"every model failed for {role!r}. Last error: {trace[-1].error}")

    def stream(self, role: str, system: str, payload: dict, trace: list[Call], on_text) -> None:
        """Writes plain text, piece by piece, as the model produces it. Tries the next model only if nothing was written yet."""
        for ref in self.ladder(role):
            call, start, wrote = Call(role, ref, False, 0.0), time.perf_counter(), False
            trace.append(call)
            try:
                for piece in strip_thinking(self._pieces(ref, system, payload, call)):
                    if piece and not wrote:
                        call.first_token = round(time.perf_counter() - start, 4)
                        wrote = True
                    on_text(piece)
                if not wrote:
                    raise ModelError("empty reply")
                call.ok = True
                return
            except ERRORS as e:
                call.error = f"{type(e).__name__}: {e}"[:200]
                if wrote:
                    raise ModelError(call.error) from e
            finally:
                call.seconds = round(time.perf_counter() - start, 4)
        raise ModelError(f"every model failed for {role!r}. Last error: {trace[-1].error}")

    def _pieces(self, ref, system, payload, call):
        provider, model = split_ref(ref)
        settings = self.config.providers[provider]
        if settings.get("kind") == "offline":
            yield offline.write(payload)
            return
        if settings.get("kind") == "anthropic":
            with self._anthropic().messages.stream(**self._claude_body(model, settings, system, payload, 0)) as s:
                yield from s.text_stream
                self._claude_end(s.get_final_message(), ref, call)
            return
        body = {**self._body(model, settings, system, payload, 0), "stream": True, "stream_options": {"include_usage": True}}
        with self.http.stream("POST", settings["base_url"] + "/chat/completions", json=body, headers=self._auth(provider)) as r:
            if r.status_code >= 400:
                r.read()
            r.raise_for_status()
            for line in r.iter_lines():
                if not line.startswith("data:") or line.endswith("[DONE]"):
                    continue
                data = json.loads(line[5:])
                self._count(ref, call, data.get("usage") or {})
                if data.get("choices"):
                    yield data["choices"][0].get("delta", {}).get("content") or ""

    def _complete(self, ref: str, role: str, system: str, payload: dict, call: Call, tokens: int = 0) -> dict:
        provider, model = split_ref(ref)
        settings = self.config.providers[provider]
        if settings.get("kind") == "offline":
            return offline.run(role, payload)
        if settings.get("kind") == "anthropic":
            message = self._anthropic().messages.create(**self._claude_body(model, settings, system, payload, tokens))
            self._claude_end(message, ref, call)
            return parse_json("".join(b.text for b in message.content if b.type == "text"))
        body = self._body(model, settings, system, payload, tokens)
        if settings.get("json_mode"):
            body["response_format"] = {"type": "json_object"}
        data = self._post(provider, "/chat/completions", body)
        self._count(ref, call, data.get("usage") or {})
        return parse_json(data["choices"][0]["message"]["content"] or "")

    @staticmethod
    def _body(model, settings, system, payload, tokens):
        body = {"model": model, **settings.get("params", {}),
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]}
        for limit in ("max_tokens", "max_completion_tokens"):  # long tasks ask for more room
            if limit in body:
                body[limit] = max(body[limit], tokens)
        return body

    def _anthropic(self):
        if self._claude is None:
            try:
                import anthropic
            except ImportError as e:
                raise ModelError('install the Claude SDK: pip install "fitrecipe[cloud]"') from e
            self._claude = anthropic.Anthropic(timeout=120, max_retries=1)
        return self._claude

    @staticmethod
    def _claude_body(model, settings, system, payload, tokens):
        params = dict(settings.get("params", {}))
        params["max_tokens"] = max(params.get("max_tokens", 4000), tokens)
        return {"model": model, **params, "system": [{"type": "text", "text": system, "cache_control": {"type": "ephemeral"}}],
                "messages": [{"role": "user", "content": json.dumps(payload, ensure_ascii=False)}]}

    def _claude_end(self, message, ref, call):
        u = message.usage
        self._count(ref, call, {"prompt_tokens": u.input_tokens + (u.cache_read_input_tokens or 0) + (u.cache_creation_input_tokens or 0),
                                "completion_tokens": u.output_tokens})
        if message.stop_reason == "refusal":  # a safety refusal comes as a normal reply: let the next model try
            raise ModelError("the model declined")

    def _count(self, ref, call, usage):
        if not usage:
            return
        call.input_tokens = usage.get("prompt_tokens") or 0
        call.output_tokens = usage.get("completion_tokens") or 0
        price = self.config.prices.get(ref, self.config.prices.get(split_ref(ref)[0]))
        call.cost_usd = None if price is None else (call.input_tokens * price[0] + call.output_tokens * price[1]) / 1e6

    def _auth(self, provider):
        return {"Authorization": f"Bearer {self._key(provider)}"}

    def warm(self):
        """Loads the writer before the first visitor asks. Only local models need it."""
        try:
            ref = self.ladder("writer")[0]
            provider, model = split_ref(ref)
            if provider == "ollama":
                root = self.config.providers[provider]["base_url"].removesuffix("/v1")
                self.http.post(root + "/api/generate", json={"model": model, "keep_alive": "30m"})
        except ERRORS:
            pass  # the site works without it; the first answer is just slower

    def _post(self, provider: str, path: str, body: dict) -> dict:
        response = self.http.post(
            self.config.providers[provider]["base_url"] + path,
            json=body, headers=self._auth(provider),
        )
        response.raise_for_status()
        return response.json()

    def embed(self, texts: list[str]) -> np.ndarray:
        provider, model = split_ref(self.profile.embeddings)
        try:
            data = self._post(provider, "/embeddings", {"model": model, "input": texts})
        except httpx.HTTPError as e:
            raise ModelError(f"embeddings failed ({self.profile.embeddings}): {e}") from e
        return np.array([row["embedding"] for row in data["data"]], dtype=np.float32)

    def available(self, ref: str) -> str:
        """Status of one model, for `fitrecipe models`."""
        provider, model = split_ref(ref)
        settings = self.config.providers[provider]
        if settings.get("kind") == "offline":
            return "ready"
        key = self._key(provider)
        if not key:
            return f"set {settings['api_key_env']}"
        try:
            headers = {"Authorization": f"Bearer {key}"}
            if provider == "anthropic":  # its model list is not part of the OpenAI-style API
                headers = {"x-api-key": key, "anthropic-version": "2023-06-01"}
            r = self.http.get(settings.get("base_url", "https://api.anthropic.com/v1") + "/models", timeout=10, headers=headers)
            r.raise_for_status()
            ids = {m["id"].removeprefix("models/") for m in r.json()["data"]}
        except (httpx.HTTPError, ValueError, KeyError) as e:
            return f"unreachable ({type(e).__name__})"
        if model in ids:
            return "ready"
        return f"run: ollama pull {model}" if provider == "ollama" else "not listed by provider"


def parse_json(text: str) -> dict:
    """Small models wrap JSON in thinking tags, code fences or chatter. Accept all three."""
    text = re.sub(r"<think>.*?</think>", "", text, flags=re.S)
    start = text.find("{")
    if start < 0:
        raise ModelError("reply has no JSON object")
    value, _ = json.JSONDecoder().raw_decode(text[start:])
    return value


def strip_thinking(pieces):
    """Some open models print <think>...</think> before the answer: it must not reach the reader."""
    head, open_tag = "", None
    for piece in pieces:
        if open_tag is False:
            yield piece
            continue
        head += piece
        seen = head.lstrip()
        if open_tag is None:
            if seen.startswith("<think>"):
                open_tag = True
            elif seen and not "<think>".startswith(seen[:7]):
                open_tag = False
                yield seen
                continue
        if open_tag and "</think>" in head:
            open_tag = False
            yield head.split("</think>", 1)[1].lstrip()
    if open_tag is None and head.strip():
        yield head.strip()
