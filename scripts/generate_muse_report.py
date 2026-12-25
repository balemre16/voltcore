"""Generate mandatory detailed Muse thinking & execution Markdown report (Section 9)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any


def parse_jsonl(path: Path) -> list[dict[str, Any]]:
    events: list[dict[str, Any]] = []
    if not path.exists():
        return events
    for line in path.read_text(encoding="utf-8", errors="replace").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            events.append(json.loads(line))
        except json.JSONDecodeError:
            continue
    return events


def main() -> int:
    if len(sys.argv) < 6:
        print("Usage: generate_muse_report.py <pkg_id> <session_id> <model> <effort> <jsonl_path> [export_json_path]")
        return 2

    pkg_id, session_id, model, effort = sys.argv[1:5]
    jsonl_path = Path(sys.argv[5])
    export_path = Path(sys.argv[6]) if len(sys.argv) > 6 else None

    events = parse_jsonl(jsonl_path)
    export_data: dict[str, Any] = {}
    if export_path and export_path.exists():
        try:
            export_data = json.loads(export_path.read_text(encoding="utf-8", errors="replace"))
        except json.JSONDecodeError:
            export_data = {}

    total_in = 0
    total_cached = 0
    total_out = 0
    total_reasoning = 0
    tool_calls = 0
    model_steps = 0
    timeline: list[str] = []
    final_answer = ""

    for idx, ev in enumerate(events):
        etype = ev.get("type") or ev.get("event") or "unknown"
        ts = ev.get("timestamp") or ev.get("ts") or ""

        if etype == "model_completed" or "usage" in ev:
            usage = ev.get("usage") or {}
            in_t = int(usage.get("input_tokens") or usage.get("prompt_tokens") or 0)
            ca_t = int(usage.get("cached_input_tokens") or usage.get("cache_read_input_tokens") or 0)
            out_t = int(usage.get("output_tokens") or usage.get("completion_tokens") or 0)
            re_t = int(usage.get("reasoning_tokens") or 0)
            if in_t or out_t or re_t:
                model_steps += 1
                total_in += in_t
                total_cached += ca_t
                total_out += out_t
                total_reasoning += re_t
                timeline.append(
                    f"- **[{ts}] `model_completed` (step {model_steps})**: "
                    f"in={in_t}, cached={ca_t}, out={out_t}, reasoning={re_t}"
                )

        if etype == "reasoning_committed":
            resp_id = ev.get("response_id", "")
            item_id = ev.get("provider_item_id", "")
            enc = ev.get("encrypted_content") or ""
            txt = ev.get("text") or ""
            timeline.append(
                f"- **[{ts}] `reasoning_committed`**: response_id=`{resp_id}`, "
                f"provider_item_id=`{item_id}`, encrypted_len={len(enc)}"
            )
            if txt.strip():
                timeline.append(f"  ```text\n  {txt.strip()}\n  ```")

        if etype == "assistant_message_committed":
            role_kind = ev.get("kind") or ev.get("channel") or "message"
            text = ev.get("text") or ev.get("content") or ""
            if isinstance(text, list):
                text = "\n".join(str(x) for x in text)
            snippet = str(text).strip()
            if snippet:
                final_answer = snippet
                short = snippet[:500] + ("..." if len(snippet) > 500 else "")
                timeline.append(f"- **[{ts}] `assistant_message_committed` ({role_kind})**:\n  > {short.replace(chr(10), chr(10) + '  > ')}")

        if etype == "assistant_tool_calls_committed":
            calls = ev.get("tool_calls") or ev.get("calls") or []
            tool_calls += len(calls)
            names = [c.get("name") or c.get("tool") or "?" for c in calls if isinstance(c, dict)]
            timeline.append(f"- **[{ts}] `assistant_tool_calls_committed`**: {len(calls)} call(s) -> `{', '.join(names)}`")

        if etype == "tool_result_batch_committed":
            results = ev.get("results") or []
            timeline.append(f"- **[{ts}] `tool_result_batch_committed`**: {len(results)} result(s)")

    est_cost = (
        (max(0, total_in - total_cached) / 1e6) * 0.085
        + (total_cached / 1e6) * 0.003
        + (total_out / 1e6) * 0.42
    )

    out_dir = Path("muse-reports")
    out_dir.mkdir(parents=True, exist_ok=True)
    report_path = out_dir / f"{pkg_id}-thinking-report.md"

    now_str = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    md = [
        f"# Muse Thinking & Execution Report — `{pkg_id}`",
        "",
        "## Session Metadata",
        f"- **Package ID:** `{pkg_id}`",
        f"- **Session ID:** `{session_id}`",
        f"- **Model:** `{model}`",
        f"- **Reasoning Effort:** `{effort}`",
        f"- **Generated:** {now_str}",
        f"- **Export Artifact:** `{export_path}`" if export_path and export_path.exists() else "- **Export Artifact:** (JSONL stream only)",
        "",
        "## Token & Cost Summary",
        "| Metric | Value |",
        "| --- | ---: |",
        f"| Model Steps | {model_steps} |",
        f"| Tool Calls | {tool_calls} |",
        f"| Input Tokens | {total_in:,} |",
        f"| Cached Input Tokens | {total_cached:,} |",
        f"| Output Tokens | {total_out:,} |",
        f"| Reasoning Tokens | {total_reasoning:,} |",
        f"| Estimated Cost (USD) | ${est_cost:.4f} |",
        "",
        "## Encrypted Reasoning Note",
        "> **Note:** The Meta Muse provider returns encrypted reasoning blobs (`reasoning_committed.encrypted_content`) "
        "with an empty plaintext `text` field. Raw internal chain-of-thought text cannot be decrypted; all observable "
        "reasoning turns, encrypted payload lengths, token counts, commentary updates, and tool invocations are recorded below.",
        "",
        "## Chronological Thinking, Commentary & Tool Timeline",
    ]
    if timeline:
        md.extend(timeline)
    else:
        md.append("- *(No structured JSONL events parsed — check raw stderr/stdout logs.)*")

    md.extend([
        "",
        "## Final Assistant Summary",
        "```text",
        final_answer or "(No final assistant message captured)",
        "```",
        "",
    ])

    report_path.write_text("\n".join(md), encoding="utf-8")

    # Append compact entry to ledger
    ledger_dir = Path("runs/muse")
    ledger_dir.mkdir(parents=True, exist_ok=True)
    ledger_entry = {
        "timestamp": now_str,
        "package_id": pkg_id,
        "session_id": session_id,
        "model": model,
        "effort": effort,
        "steps": model_steps,
        "tool_calls": tool_calls,
        "input_tokens": total_in,
        "cached_tokens": total_cached,
        "output_tokens": total_out,
        "reasoning_tokens": total_reasoning,
        "est_cost_usd": round(est_cost, 5),
        "report": str(report_path),
    }
    with (ledger_dir / "ledger.jsonl").open("a", encoding="utf-8") as f:
        f.write(json.dumps(ledger_entry) + "\n")

    print(
        f"[MUSE SUMMARY] pkg={pkg_id} steps={model_steps} tools={tool_calls} "
        f"in={total_in} out={total_out} reasoning={total_reasoning} est=${est_cost:.4f} report={report_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
