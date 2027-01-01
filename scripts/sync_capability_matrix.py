"""Generate the built-in adapter capability tables from Kedi metadata."""

from __future__ import annotations

import argparse
import os
from pathlib import Path
from typing import Any

os.environ.setdefault("LITELLM_LOCAL_MODEL_COST_MAP", "True")

from kedi.agent_adapter import (
    A2AAdapter,
    ACPAdapter,
    ClaudeAdapter,
    CodexAdapter,
    LangChainAdapter,
    PydanticAdapter,
)  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
MATRIX_PATH = ROOT / "docs" / "reference" / "capability-matrix.md"
START_MARKER = "<!-- BEGIN GENERATED ADAPTER CAPABILITIES -->"
END_MARKER = "<!-- END GENERATED ADAPTER CAPABILITIES -->"

ADAPTERS = (
    ("Pydantic AI", PydanticAdapter),
    ("LangChain", LangChainAdapter),
    ("Claude Agent SDK", ClaudeAdapter),
    ("Codex App Server", CodexAdapter),
    ("ACP", ACPAdapter),
    ("A2A", A2AAdapter),
)
CAPABILITIES = (
    ("Capability composition", "supports_capabilities"),
    ("On-demand capability tools", "supports_deferred_tools"),
    ("Structured output", "supports_structured_output"),
    ("Kedi tool registration", "supports_tool_registration"),
    ("Kedi-declared MCP", "supports_mcp"),
    ("Profile override", "supports_profile_override"),
    ("Model override", "supports_model_override"),
    ("Effort", "supports_effort"),
    ("Settings", "supports_settings"),
    ("Code mode", "supports_codemode"),
    ("Code mode output fields", "supports_codemode_submit_outputs"),
    ("Native approvals", "supports_native_approvals"),
    ("Dynamic native approval handler", "supports_native_approval_handler"),
    ("Foreground subagents", "supports_subagents"),
    ("Background subagents", "supports_background_subagents"),
    ("Live subagent input", "supports_live_subagent_input"),
    ("Subagent interruption", "supports_subagent_interrupt"),
    ("Artifacts", "supports_artifacts"),
    ("Native artifacts", "supports_native_artifacts"),
    ("Stateful history", "supports_stateful_history"),
    ("History replay", "supports_history_replay"),
    ("Native compaction", "supports_native_compaction"),
    ("Request budget", "supports_request_budget"),
    ("Tool attempt budget", "supports_tool_attempt_budget"),
    ("Input token budget", "supports_input_token_budget"),
    ("Token usage", "supports_token_usage"),
    ("Semantic stream events", "supports_stream_events"),
    ("Native history processing", "supports_history_processing"),
    ("Media input", "supports_media_input"),
    ("Image output", "supports_image_output"),
    ("Speech output", "supports_audio_output"),
    ("Native structured output", "supports_native_structured_output"),
    ("Native tool calling", "supports_native_tool_calling"),
    ("Agent lifecycle hooks", "hooks"),
)


def _availability(
    value: bool | None,
    *,
    adapter_name: str,
    attribute: str,
) -> str:
    if adapter_name == "A2A" and attribute == "supports_structured_output" and value is None:
        return "conditional"
    return "yes" if value is True else "no"


def _table(adapters: tuple[tuple[str, type[Any]], ...]) -> str:
    headings = ["Capability", *(name for name, _ in adapters)]
    lines = [
        "| " + " | ".join(headings) + " |",
        "| --- | " + " | ".join(":---:" for _ in adapters) + " |",
    ]
    for label, attribute in CAPABILITIES:
        values = (
            _availability(
                getattr(adapter.capabilities, attribute) is not None
                if attribute == "hooks"
                else getattr(adapter.capabilities, attribute),
                adapter_name=name,
                attribute=attribute,
            )
            for name, adapter in adapters
        )
        lines.append("| " + " | ".join((label, *values)) + " |")
    return "\n".join(lines)


def _generated_section() -> str:
    frameworks = tuple(adapter for adapter in ADAPTERS if adapter[1].kind == "agent-framework")
    harnesses = tuple(adapter for adapter in ADAPTERS if adapter[1].kind == "agent-harness")
    return "\n".join(
        (
            START_MARKER,
            "## Framework Adapters",
            "",
            _table(frameworks),
            "",
            "## Agent Harnesses",
            "",
            _table(harnesses),
            END_MARKER,
        )
    )


def _updated_document(document: str) -> str:
    if document.count(START_MARKER) != 1 or document.count(END_MARKER) != 1:
        raise ValueError(
            f"{MATRIX_PATH.relative_to(ROOT)} must contain exactly one generated section"
        )
    before, remainder = document.split(START_MARKER, maxsplit=1)
    _, after = remainder.split(END_MARKER, maxsplit=1)
    return before + _generated_section() + after


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--check",
        action="store_true",
        help="fail when the committed matrix differs from adapter metadata",
    )
    args = parser.parse_args()

    document = MATRIX_PATH.read_text(encoding="utf-8")
    updated = _updated_document(document)
    if args.check:
        if updated != document:
            raise SystemExit(
                "Adapter capability matrix is stale; run python scripts/sync_capability_matrix.py"
            )
        print("Adapter capability matrix matches Kedi metadata")
        return

    MATRIX_PATH.write_text(updated, encoding="utf-8")
    print(f"Updated {MATRIX_PATH.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
