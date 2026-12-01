"""Recon's own LLM.

Recon calls Claude through the Claude Code CLI in print mode, so it runs on the user's existing Claude
subscription instead of an API key. Every call is locked down:

- no built-in tools (`--tools ""`), so the model can't read or write files or run commands;
- no MCP servers (`--strict-mcp-config`), no user or project settings (so no hooks or plugins);
- no saved session, and an empty working directory, so no CLAUDE.md or history leaks in;
- output constrained by a JSON schema, then validated again by Pydantic in the caller.

Each call is a fresh, short prompt: nothing from the caller's conversation history is ever sent.
"""

from __future__ import annotations

import json
import shutil
import subprocess
import tempfile
from typing import Protocol

from . import config


class LLMError(RuntimeError):
    pass


class LLM(Protocol):
    def complete_json(self, *, system: str, prompt: str, schema: dict) -> dict: ...


class ClaudeCLI:
    def __init__(self, model: str | None = None, timeout: float = 120.0, executable: str | None = None):
        self.model = model or config.model()
        self.timeout = timeout
        self.executable = executable or shutil.which("claude")
        self._workdir = tempfile.mkdtemp(prefix="recon-llm-")

    def complete_json(self, *, system: str, prompt: str, schema: dict) -> dict:
        if not self.executable:
            raise LLMError("The 'claude' CLI was not found on PATH.")
        cmd = [
            self.executable, "-p",
            "--output-format", "json",
            "--tools", "",
            "--strict-mcp-config",
            "--setting-sources", "",
            "--no-session-persistence",
            "--system-prompt", system,
            "--json-schema", json.dumps(schema),
            "--model", self.model,
        ]
        try:
            proc = subprocess.run(cmd, input=prompt, capture_output=True, text=True, encoding="utf-8",
                                  timeout=self.timeout, cwd=self._workdir)
        except subprocess.TimeoutExpired as exc:
            raise LLMError(f"LLM call timed out after {self.timeout}s") from exc
        if proc.returncode != 0:
            raise LLMError(f"claude exited with {proc.returncode}: {(proc.stderr or proc.stdout)[:500]}")
        try:
            envelope = json.loads(proc.stdout)
        except json.JSONDecodeError as exc:
            raise LLMError(f"claude returned non-JSON output: {proc.stdout[:300]}") from exc
        if envelope.get("is_error") or envelope.get("subtype") != "success":
            raise LLMError(f"claude reported an error: {str(envelope.get('result'))[:300]}")
        data = envelope.get("structured_output")
        if data is None:
            try:
                data = json.loads(envelope.get("result") or "")
            except json.JSONDecodeError as exc:
                raise LLMError("claude returned no structured output") from exc
        if not isinstance(data, dict):
            raise LLMError("structured output was not a JSON object")
        return data
