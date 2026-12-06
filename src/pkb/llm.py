"""Thin Ollama /api/chat client with schema-constrained JSON output (adapted from the astro-agent project).
One request, no hidden retries: retry policy belongs to the caller, where it is bounded and visible."""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Any, Protocol

import requests

from pkb.config import Settings
from pkb.errors import LLMBadResponse, LLMError, LLMModelMissing, LLMUnavailable

_THINK_RE = re.compile(r"<think>.*?</think>", re.DOTALL)


@dataclass
class LLMResult:
    data: Any
    raw: str
    prompt_tokens: int = 0
    completion_tokens: int = 0
    seconds: float = 0.0


class LLM(Protocol):
    model: str

    def chat_json(self, messages: list[dict[str, str]], schema: dict[str, Any]) -> LLMResult: ...

    def runtime_info(self) -> dict[str, Any]: ...

    def health(self) -> dict[str, Any]: ...


@dataclass
class OllamaClient:
    host: str
    model: str
    options: dict[str, Any]
    think: bool | None = False
    keep_alive: str | None = "10m"
    timeout: float = 180.0
    session: Any = field(default=requests, repr=False)

    @classmethod
    def from_settings(cls, s: Settings) -> "OllamaClient":
        return cls(s.ollama_host.rstrip("/"), s.llm_model, s.generation_options(), s.think, s.keep_alive, s.request_timeout_s)

    def chat_json(self, messages: list[dict[str, str]], schema: dict[str, Any]) -> LLMResult:
        payload: dict[str, Any] = {"model": self.model, "messages": messages, "stream": False, "format": schema, "options": self.options}
        if self.think is not None:
            payload["think"] = self.think
        if self.keep_alive:
            payload["keep_alive"] = self.keep_alive
        body = self._post("/api/chat", payload)
        content = _THINK_RE.sub("", (body.get("message") or {}).get("content", "")).strip()
        try:
            data = json.loads(content)
        except json.JSONDecodeError as exc:
            raise LLMBadResponse(f"The model returned non-JSON output: {content[:200]!r}") from exc
        return LLMResult(data=data, raw=content, prompt_tokens=int(body.get("prompt_eval_count") or 0),
                         completion_tokens=int(body.get("eval_count") or 0), seconds=float(body.get("total_duration") or 0) / 1e9)

    def runtime_info(self) -> dict[str, Any]:
        info: dict[str, Any] = {"host": self.host, "model": self.model, "options": dict(self.options), "think": self.think}
        try:
            info["ollama_version"] = self._get("/api/version").get("version")
            tags = self._get("/api/tags").get("models", [])
            tag = next((m for m in tags if m.get("name") == self.model or m.get("model") == self.model), None)
            info["model_digest"] = (tag or {}).get("digest")
            info["model_details"] = (tag or {}).get("details")
        except (LLMUnavailable, LLMBadResponse):
            info["ollama_version"] = None
        return info

    def health(self) -> dict[str, Any]:
        try:
            version = self._get("/api/version", timeout=3).get("version")
            tags = self._get("/api/tags", timeout=3).get("models", [])
        except (LLMUnavailable, LLMBadResponse) as exc:
            return {"reachable": False, "model_present": False, "version": None, "error": str(exc)}
        names = {m.get("name") for m in tags} | {m.get("model") for m in tags}
        return {"reachable": True, "model_present": self.model in names, "version": version, "error": None}

    def _post(self, path: str, payload: dict[str, Any]) -> dict[str, Any]:
        try:
            resp = self.session.post(self.host + path, json=payload, timeout=self.timeout)
        except requests.Timeout as exc:
            raise LLMError(f"Ollama did not answer within {self.timeout:g} s.",
                           "The model may still be loading (first request) or the machine is slow: raise PKB_REQUEST_TIMEOUT_S or use a smaller model.") from exc
        except requests.ConnectionError as exc:
            raise LLMUnavailable(f"Cannot reach Ollama at {self.host}: {exc}") from exc
        return self._json(resp)

    def _get(self, path: str, timeout: float | None = None) -> dict[str, Any]:
        try:
            resp = self.session.get(self.host + path, timeout=timeout or self.timeout)
        except (requests.ConnectionError, requests.Timeout) as exc:
            raise LLMUnavailable(f"Cannot reach Ollama at {self.host}: {exc}") from exc
        return self._json(resp)

    def _json(self, resp) -> dict[str, Any]:
        if resp.status_code == 404:
            raise LLMModelMissing(f"Ollama reports model '{self.model}' is not installed ({resp.text[:200]})")
        if resp.status_code != 200:
            raise LLMBadResponse(f"Ollama HTTP {resp.status_code}: {resp.text[:300]}")
        try:
            return resp.json()
        except ValueError as exc:
            raise LLMBadResponse(f"Ollama returned invalid JSON: {resp.text[:200]!r}") from exc
