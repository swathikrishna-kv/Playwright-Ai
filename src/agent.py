from __future__ import annotations

import asyncio
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Literal

from claude_agent_sdk import ClaudeAgentOptions, query  # type: ignore[reportMissingImports]
from claude_agent_sdk.types import (
    AssistantMessage,
    ResultMessage,
    TextBlock,
    ThinkingBlock,
    ToolResultBlock,
    ToolUseBlock,
)

from src.excel_parser import TestCase

logger = logging.getLogger(__name__)

AgentResponseSource = Literal["result", "structured_output", "assistant_fallback", "unknown"]

# Claude CLI `--json-schema`: constrains final output and helps populate ResultMessage / structured output.
_SUITE_JSON_SCHEMA: dict[str, Any] = {
    "type": "object",
    "properties": {
        "feature_name": {"type": "string"},
        "page_object_code": {"type": "string"},
        "page_actions_code": {"type": "string"},
        "test_code": {"type": "string"},
        "conftest_code": {"type": "string"},
        "reasoning": {"type": "string"},
    },
    "required": [
        "feature_name",
        "page_object_code",
        "page_actions_code",
        "test_code",
        "conftest_code",
        "reasoning",
    ],
    "additionalProperties": False,
}


def _preview_text(text: str, max_chars: int = 700) -> str:
    """Short, log-safe excerpt for error messages (newlines normalized)."""
    collapsed = " ".join(text.split())
    if len(collapsed) <= max_chars:
        return collapsed
    return collapsed[:max_chars].rstrip() + "…"


def _extract_json_object(
    text: str,
    *,
    response_source: AgentResponseSource = "unknown",
) -> dict[str, Any]:
    raw = text.strip()
    if not raw:
        raise ValueError(
            "Agent returned empty text, so no JSON could be parsed.\n"
            "How to fix: Check logs for claude_cli_stderr, SDK errors, or failed sessions above; "
            "confirm ANTHROPIC_API_KEY and network. If the session stopped early, rerun after fixing the underlying error."
        )

    if raw.startswith("```"):
        lines = raw.splitlines()
        if len(lines) >= 3 and lines[0].startswith("```") and lines[-1].startswith("```"):
            raw = "\n".join(lines[1:-1]).strip()

    try:
        parsed = json.loads(raw)
        if isinstance(parsed, dict):
            return parsed
        raise ValueError(
            "Agent JSON was valid but top-level value was not an object.\n"
            f"Got {type(parsed).__name__}. Expected a JSON object with keys: "
            "feature_name, page_object_code, page_actions_code, test_code, conftest_code, reasoning.\n"
            "How to fix: Adjust the prompt or model so it returns a single JSON object at the root, not an array or primitive."
        )
    except json.JSONDecodeError:
        pass

    start = raw.find("{")
    if start == -1:
        src_hint = ""
        if response_source == "assistant_fallback":
            src_hint = (
                "\nContext: Claude Agent SDK left ResultMessage.result empty, so the parser used the "
                "last assistant message. That often contains tool narration or prose instead of the "
                "final JSON payload.\n"
                "How to fix: Ensure the bundled Claude Code CLI/session completes with a final answer; "
                "upgrade claude_agent_sdk / CLI if needed; make sure the assistant ends with one JSON "
                "object only (see prompt output rules).\n"
            )
        raise ValueError(
            "Could not parse agent output as JSON: no `{` character found (no JSON object present).\n"
            f"{src_hint}"
            "How to fix: The model must reply with one JSON object containing "
            "feature_name, page_object_code, page_actions_code, test_code, conftest_code, reasoning.\n"
            f"Preview of what was returned ({len(text)} chars): {_preview_text(text)}\n"
        )

    in_string = False
    escape = False
    depth = 0
    end = -1

    for idx, ch in enumerate(raw[start:], start=start):
        if in_string:
            if escape:
                escape = False
            elif ch == "\\":
                escape = True
            elif ch == '"':
                in_string = False
            continue

        if ch == '"':
            in_string = True
        elif ch == "{":
            depth += 1
        elif ch == "}":
            depth -= 1
            if depth == 0:
                end = idx + 1
                break

    if end == -1:
        raise ValueError(
            "Could not parse agent output as JSON: found `{` but no balanced closing `}` "
            "(truncated or malformed object).\n"
            "How to fix: Ensure the full JSON object is emitted in one response; reduce tool noise or "
            "increase limits if output was cut off.\n"
            f"Preview: {_preview_text(raw[start:])}\n"
        )

    fragment = raw[start:end]
    try:
        parsed = json.loads(fragment)
    except json.JSONDecodeError as exc:
        raise ValueError(
            "Could not parse extracted JSON object.\n"
            f"JSONDecodeError at column {exc.colno}: {exc.msg}\n"
            "How to fix: Ask the model for strictly valid JSON (escape quotes/newlines in code strings). "
            "Invalid JSON cannot be recovered automatically.\n"
            f"Fragment preview: {_preview_text(fragment)}\n"
        ) from exc

    if not isinstance(parsed, dict):
        raise ValueError(
            "Expected JSON object response from agent.\n"
            f"How to fix: Top-level JSON must be an object; got {type(parsed).__name__}."
        )
    return parsed


@dataclass
class GeneratedSuite:
    feature_name: str
    page_object_code: str
    page_actions_code: str
    test_code: str
    conftest_code: str
    reasoning: str


def _build_system_prompt() -> str:
    return (
        "You are a senior Playwright QA automation engineer.\n\n"
        "Task:\n"
        "- Generate Python pytest + async Playwright test suite code from the provided test cases.\n"
        "- Cover EXACTLY the provided test cases — one test function per input case, no extra cases.\n"
        "- Do NOT add helper / accessibility / robustness / no-results / smoke tests beyond the input.\n"
        "- STRICT WORKFLOW REQUIREMENT: Before writing selectors or test steps, open the live app in a browser "
        "using available tools (Skill/Bash Playwright commands), navigate the relevant flow, and inspect real DOM output.\n\n"
        "Code requirements:\n"
        "- Use layered structure: page_object_code, page_actions_code, test_code, conftest_code.\n"
        "- Use stable, explicit selectors captured from live browser interaction.\n"
        "- Never invent selectors. Do NOT assume data-testid values, element IDs, text labels, or DOM structure.\n"
        "- If a selector cannot be verified from live interaction, state that explicitly in reasoning and use the "
        "most conservative fallback selector seen in the DOM output.\n"
        "- Keep conftest independent from optional plugins.\n\n"
        "Output:\n"
        "- Return ONLY valid JSON matching the requested shape.\n"
        "- Required keys: feature_name, page_object_code, page_actions_code, test_code, conftest_code, reasoning.\n"
        "- `test_code` MUST contain exactly N test functions where N == number of input test cases; no helpers "
        "or extra classes.\n"
        "- In reasoning, include a short 'Live DOM evidence' note listing which `playwright-cli snapshot` calls were "
        "made and which refs/attributes were used to build selectors.\n"
        "- Put the full JSON in normal assistant text (the user-visible reply). Do not put the only copy "
        "of the JSON solely inside extended thinking.\n"
    )


def _build_user_prompt(feature_name: str, cases: list[TestCase]) -> str:
    payload = {
        "feature": feature_name,
        "test_cases": [case.to_dict() for case in cases],
        "base_url": "https://ohbyozy.com/",
        "requirements": {
            "output": [
                "feature_name",
                "page_object_code",
                "page_actions_code",
                "test_code",
                "conftest_code",
                "reasoning",
            ],
        },
    }
    return (
        f"{_build_system_prompt()}\n\n"
        "Generate a complete test suite from the structured test cases below.\n"
        f"{json.dumps(payload, ensure_ascii=True, indent=2)}"
    )


def _parse_generated_suite(payload: dict[str, Any]) -> GeneratedSuite:
    required = [
        "feature_name",
        "page_object_code",
        "page_actions_code",
        "test_code",
        "conftest_code",
        "reasoning",
    ]
    missing = [key for key in required if key not in payload]
    if missing:
        raise ValueError(f"Agent response missing required keys: {', '.join(missing)}")

    return GeneratedSuite(
        feature_name=str(payload["feature_name"]),
        page_object_code=str(payload["page_object_code"]),
        page_actions_code=str(payload["page_actions_code"]),
        test_code=str(payload["test_code"]),
        conftest_code=str(payload["conftest_code"]),
        reasoning=str(payload["reasoning"]),
    )


def _assistant_text_blocks_only(blocks: list[Any]) -> str:
    """Visible assistant text only (TextBlock). Excludes thinking/tools — use for JSON extraction."""
    parts: list[str] = []
    for block in blocks:
        if isinstance(block, TextBlock):
            parts.append(block.text)
    return "\n".join(parts).strip()


def _assistant_blocks_to_text(blocks: list[Any]) -> str:
    """Flatten AssistantMessage content blocks into a single string (debug / last-resort fallback)."""
    parts: list[str] = []
    for block in blocks:
        if isinstance(block, TextBlock):
            parts.append(block.text)
        elif isinstance(block, ThinkingBlock):
            snippet = block.thinking.strip()
            if len(snippet) > 800:
                snippet = snippet[:800] + "…"
            parts.append(f"[thinking]\n{snippet}")
        elif isinstance(block, ToolUseBlock):
            parts.append(f"[tool:{block.name}]\n{json.dumps(block.input, ensure_ascii=True)}")
        elif isinstance(block, ToolResultBlock):
            content = block.content
            if isinstance(content, str):
                parts.append(content)
            elif content is not None:
                parts.append(json.dumps(content, ensure_ascii=True))
    return "\n".join(parts).strip()


def _stderr_sink(line: str) -> None:
    line = line.rstrip("\n")
    if line.strip():
        logger.warning("claude_cli_stderr: %s", line[:4000])


def _summarize_tool_input(tool_name: str, tool_input: Any, max_chars: int = 400) -> str:
    """Compact, log-friendly summary of a tool invocation's input dict."""
    try:
        if isinstance(tool_input, dict):
            if tool_name == "Bash" and "command" in tool_input:
                return _preview_text(str(tool_input["command"]), max_chars)
            return _preview_text(json.dumps(tool_input, ensure_ascii=True), max_chars)
        return _preview_text(str(tool_input), max_chars)
    except Exception:
        return "<unserializable input>"


def _summarize_tool_result(content: Any, max_chars: int = 300) -> str:
    """Short preview of tool result content for the generation log."""
    if content is None:
        return ""
    if isinstance(content, str):
        return _preview_text(content, max_chars)
    try:
        return _preview_text(json.dumps(content, ensure_ascii=True), max_chars)
    except Exception:
        return "<unserializable result>"


async def _run_agent_query(prompt: str, cwd: Path, model: str) -> tuple[str, AgentResponseSource]:
    options = ClaudeAgentOptions(
        cwd=str(cwd),
        model=model,
        setting_sources=["user", "project"],
        allowed_tools=["Skill", "Bash"],
        permission_mode="dontAsk",
        stderr=_stderr_sink,
        # Avoid model putting the only deliverable in extended thinking (no `{` in user-visible text).
        thinking={"type": "disabled"},
        # CLI maps this to `--json-schema` so the session targets structured final output.
        output_format={"type": "json_schema", "schema": _SUITE_JSON_SCHEMA},
    )

    last_result: ResultMessage | None = None
    last_assistant_text_full = ""
    assistant_visible_text_segments: list[str] = []
    message_index = 0

    async for message in query(prompt=prompt, options=options):
        message_index += 1
        logger.debug("sdk_message #%s type=%s", message_index, type(message).__name__)

        if isinstance(message, ResultMessage):
            last_result = message
            if message.permission_denials:
                logger.warning("sdk_permission_denials: %s", message.permission_denials)
            if message.is_error:
                logger.error(
                    "sdk_result is_error=True subtype=%s stop_reason=%s errors=%s session_id=%s",
                    message.subtype,
                    message.stop_reason,
                    message.errors,
                    message.session_id,
                )
            elif message.errors:
                logger.warning("sdk_result errors field: %s", message.errors)

        elif isinstance(message, AssistantMessage):
            if message.error:
                logger.error("assistant_message error field=%s", message.error)
            for block in message.content:
                if isinstance(block, ToolUseBlock):
                    cmd_summary = _summarize_tool_input(block.name, block.input)
                    logger.info(
                        "agent_tool_call #%s name=%s input=%s",
                        message_index,
                        block.name,
                        cmd_summary,
                    )
                elif isinstance(block, ToolResultBlock):
                    result_preview = _summarize_tool_result(block.content)
                    logger.info(
                        "agent_tool_result #%s preview=%s",
                        message_index,
                        result_preview,
                    )
            visible = _assistant_text_blocks_only(message.content)
            if visible:
                assistant_visible_text_segments.append(visible)
            extracted = _assistant_blocks_to_text(message.content)
            if extracted:
                last_assistant_text_full = extracted

    if message_index == 0:
        raise RuntimeError(
            "Claude Agent SDK produced no messages. "
            "Check ANTHROPIC_API_KEY, network, and logs above for claude_cli_stderr lines."
        )

    if last_result is not None:
        if last_result.is_error or (last_result.errors and len(last_result.errors) > 0):
            raise RuntimeError(
                "Claude Agent SDK reported a failed session: "
                f"subtype={last_result.subtype!r} stop_reason={last_result.stop_reason!r} "
                f"errors={last_result.errors!r}"
            )
        # `output_format={"type": "json_schema", ...}` is configured, so structured_output is
        # the canonical answer. Prefer it over `result`, which often holds a prose summary
        # (sometimes containing `{`-shaped code snippets) that confuses JSON extraction.
        if last_result.structured_output is not None:
            return json.dumps(last_result.structured_output, ensure_ascii=True), "structured_output"
        if isinstance(last_result.result, str) and last_result.result.strip():
            return last_result.result.strip(), "result"

    combined_visible = "\n\n".join(assistant_visible_text_segments).strip()
    if combined_visible:
        logger.info(
            "using AssistantMessage TextBlock fallback (%s chars from %s turn(s)) — ResultMessage.result was empty",
            len(combined_visible),
            len(assistant_visible_text_segments),
        )
        return combined_visible, "assistant_fallback"

    if last_assistant_text_full:
        logger.info(
            "using AssistantMessage full fallback (%s chars, includes tools/thinking) — no TextBlock content",
            len(last_assistant_text_full),
        )
        return last_assistant_text_full, "assistant_fallback"

    raise RuntimeError(
        "Claude Agent SDK returned no usable text. "
        f"messages_seen={message_index} last_result={last_result!r}"
    )


def generate_suite_with_agent(
    feature_name: str,
    cases: list[TestCase],
    workspace_root: str | Path,
    model: str,
) -> GeneratedSuite:
    logger.info("agent run start feature=%s model=%s", feature_name, model)
    prompt = _build_user_prompt(feature_name, cases)
    result_text, response_source = asyncio.run(
        _run_agent_query(prompt=prompt, cwd=Path(workspace_root), model=model)
    )
    payload = _extract_json_object(result_text, response_source=response_source)
    suite = _parse_generated_suite(payload)
    logger.info("agent run complete feature=%s", suite.feature_name)
    return suite
