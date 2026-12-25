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

    total_in = 0
    total_cached = 0
    total_out = 0
    total_reasoning = 0
    tool_calls = 0
    model_steps = 0
    timeline: list[str] = []
    final_answer = ""

    for ev in events:
        pt = ev.get("payload_type") or ev.get("type") or ""
        payload = ev.get("payload") if isinstance(ev.get("payload"), dict) else ev
        ts = ev.get("recorded_at") or ev.get("timestamp") or ""

        if pt == "run.usage":
            models = payload.get("models") or []
            for m in models:
                total_in += int(m.get("input_tokens") or 0)
                total_cached += int(m.get("cached_tokens") or 0)
                total_out += int(m.get("output_tokens") or 0)
                total_reasoning += int(m.get("reasoning_tokens") or 0)
                model_steps += int(m.get("calls") or 0)
            timeline.append(
                f"- **[{ts}] `run.usage`**: calls={model_steps}, "
                f"in={total_in:,}, cached={total_cached:,}, out={total_out:,}, reasoning={total_reasoning:,}"
            )
        elif pt == "task.lifecycle.proposed":
            tool_calls += 1
            ev_inner = payload.get("event") if isinstance(payload.get("event"), dict) else {}
            tool_name = ev_inner.get("tool_name") or ev_inner.get("kind") or "tool"
            timeline.append(f"- **[{ts}] `task.lifecycle.proposed`** (#{tool_calls}): `{tool_name}`")
        elif pt == "task.lifecycle.failed":
            ev_inner = payload.get("event") if isinstance(payload.get("event"), dict) else {}
            err = str(ev_inner.get("error") or ev_inner.get("reason") or "failed")[:200]
            timeline.append(f"- **[{ts}] `task.lifecycle.failed`**: {err}")
        elif pt == "run.terminal.completed":
            final_answer = str(payload.get("text") or "").strip()
            timeline.append(f"- **[{ts}] `run.terminal.completed`**: terminal=`{payload.get('terminal')}`")
        elif pt == "reasoning_committed":
            enc = payload.get("encrypted_content") or ""
            txt = payload.get("text") or ""
            timeline.append(f"- **[{ts}] `reasoning_committed`**: encrypted_len={len(enc)}")
            if txt.strip():
                timeline.append(f"  ```text\n  {txt.strip()}\n  ```")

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
        f"| Model Steps (Calls) | {model_steps} |",
        f"| Tool Calls Proposed | {tool_calls} |",
        f"| Input Tokens | {total_in:,} |",
        f"| Cached Input Tokens | {total_cached:,} |",
        f"| Output Tokens | {total_out:,} |",
        f"| Reasoning Tokens | {total_reasoning:,} |",
        f"| Estimated Cost (USD) | ${est_cost:.4f} |",
        "",
        "## Encrypted Reasoning Note",
        "> **Note:** The Meta Muse provider returns encrypted reasoning blobs (`reasoning_committed.encrypted_content`) "
        "with an empty plaintext `text` field. Raw internal chain-of-thought text cannot be decrypted; all observable "
        "reasoning token counts (`reasoning_tokens`), tool lifecycle events, and final summary are recorded below.",
        "",
        "## Chronological Execution & Tool Timeline",
    ]
    if timeline:
        md.extend(timeline[:150])
        if len(timeline) > 150:
            md.append(f"- *(... {len(timeline) - 150} additional events omitted for brevity; full trace in export JSON)*")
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
        f"in={total_in} cached={total_cached} out={total_out} reasoning={total_reasoning} "
        f"est=${est_cost:.4f} report={report_path}"
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
