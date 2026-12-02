"""Command-line interface for running drone security demos, follow-up Q&A, and benchmarks."""

import argparse
import re
import sys
import time
from typing import Sequence

from drone_agent.agent import SecurityAgent
from drone_agent.models import Severity
from drone_agent.simulator import generate_benchmark_frames, generate_scenario

RESET = "\033[0m"
BOLD = "\033[1m"
DIM = "\033[2m"
CYAN = "\033[36m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
RED = "\033[31m"
MAGENTA = "\033[35m"

_ANSI_RE = re.compile(r"\033\[[0-9;]*m")


def _visible_len(text: str) -> int:
    return len(_ANSI_RE.sub("", text))


def _pad(text: str, width: int) -> str:
    return text + " " * max(0, width - _visible_len(text))


def format_table(headers: list[str], rows: list[list[str]]) -> str:
    """Render a bordered ASCII table with ANSI-colored headers."""
    widths = [len(h) for h in headers]
    for row in rows:
        for i, cell in enumerate(row):
            widths[i] = max(widths[i], _visible_len(cell))

    sep = "+" + "+".join("-" * (w + 2) for w in widths) + "+"
    header_line = (
        "|"
        + "|".join(f" {BOLD}{CYAN}{_pad(h, widths[i])}{RESET} " for i, h in enumerate(headers))
        + "|"
    )
    lines = [sep, header_line, sep]
    for row in rows:
        lines.append(
            "|"
            + "|".join(f" {_pad(cell, widths[i])} " for i, cell in enumerate(row))
            + "|"
        )
    lines.append(sep)
    return "\n".join(lines)


def _severity_badge(severity: Severity) -> str:
    color = {
        Severity.CRITICAL: RED,
        Severity.WARNING: YELLOW,
        Severity.INFO: CYAN,
    }.get(severity, RESET)
    return f"{BOLD}{color}{severity.value.upper()}{RESET}"


def _format_query_response(agent: SecurityAgent, question: str) -> str:
    """Format an agent query response as a colored table when applicable."""
    q_lower = question.strip().lower()

    if "what objects" in q_lower or "list objects" in q_lower:
        objects = agent.indexer.list_objects()
        if not objects:
            return f"{YELLOW}No objects were detected in the patrol.{RESET}"
        rows = [
            [
                f"{GREEN}{obj}{RESET}",
                str(agent.context.recurrence_count(obj)),
                str(agent.context.visit_count(obj)),
            ]
            for obj in objects
        ]
        return format_table(["Object", "Frames", "Visits"], rows)

    if "how many" not in q_lower and "summary" not in q_lower and "alert" not in q_lower:
        from drone_agent.agent import _extract_search_terms

        terms = _extract_search_terms(question)
        matches = agent.indexer.query_by_object(terms) if terms else []
        if matches:
            rows = [
                [
                    f"{CYAN}{f.frame_id}{RESET}",
                    f.telemetry.timestamp.strftime("%H:%M"),
                    f"{MAGENTA}{f.telemetry.zone}{RESET}",
                    f.caption,
                ]
                for f in matches
            ]
            return format_table(["Frame", "Time", "Zone", "Caption"], rows)

    answer = agent.answer_question(question)
    return f"{GREEN}{answer}{RESET}"


def build_parser() -> argparse.ArgumentParser:
    """Create the argparse CLI parser."""
    parser = argparse.ArgumentParser(
        prog="drone-agent",
        description="Drone Security Analyst Agent CLI",
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    demo_parser = subparsers.add_parser("demo", help="Run a patrol scenario demo.")
    demo_parser.add_argument(
        "--scenario",
        choices=["daily", "emergency"],
        default="daily",
        help="Patrol scenario to simulate (default: daily).",
    )
    demo_parser.add_argument(
        "--db",
        default=":memory:",
        help="Optional SQLite database path (default: in-memory).",
    )
    demo_parser.add_argument(
        "--interactive",
        action="store_true",
        help="Start an interactive follow-up Q&A prompt after the demo.",
    )
    demo_parser.add_argument(
        "--no-interactive",
        action="store_true",
        help="Disable interactive follow-up Q&A prompt even in a terminal.",
    )

    query_parser = subparsers.add_parser("query", help="Ask a question about a patrol.")
    query_parser.add_argument("text", help="Natural-language question or search text.")
    query_parser.add_argument(
        "--scenario",
        choices=["daily", "emergency"],
        default="daily",
        help="Patrol scenario to load when using in-memory DB (default: daily).",
    )
    query_parser.add_argument(
        "--db",
        default=":memory:",
        help="Optional SQLite database path (default: in-memory).",
    )

    bench_parser = subparsers.add_parser("benchmark", help="Benchmark frame ingestion and query latency.")
    bench_parser.add_argument(
        "--frames",
        type=int,
        default=1000,
        help="Number of synthetic frames to process (default: 1000).",
    )

    return parser


def run_demo(
    scenario: str,
    db_path: str = ":memory:",
    interactive: bool = False,
    no_interactive: bool = False,
) -> int:
    """Run a simulated patrol scenario and print colored tables for alerts and recommendations."""
    frames = generate_scenario(scenario)
    with SecurityAgent(db_path=db_path) as agent:
        for frame in frames:
            agent.process_frame(frame)

        print(f"{BOLD}{CYAN}Scenario: {scenario}{RESET}")
        print(f"{GREEN}{agent.summarize_patrol()}{RESET}\n")

        if agent.alerts.alerts:
            print(f"{BOLD}Alerts:{RESET}")
            alert_rows = [
                [
                    _severity_badge(a.severity),
                    a.rule,
                    a.timestamp.strftime("%H:%M"),
                    str(a.frame_ids),
                    a.message,
                ]
                for a in agent.alerts.alerts
            ]
            print(format_table(["Severity", "Rule", "Time", "Frames", "Message"], alert_rows))
        else:
            print(f"{GREEN}Alerts: none{RESET}")

        print(f"\n{BOLD}Recommendations:{RESET}")
        for rec in agent.recommend_actions():
            print(f"  {CYAN}•{RESET} {rec}")

        should_prompt = interactive or (not no_interactive and sys.stdin.isatty())
        if should_prompt:
            print(
                f"\n{DIM}Ask follow-up questions (e.g. 'What objects were in the video?', "
                f"'show all truck events', or 'exit'):{RESET}"
            )
            while True:
                try:
                    question = input(f"{BOLD}{CYAN}follow-up>{RESET} ").strip()
                except EOFError:
                    break
                if not question or question.lower() in {"exit", "quit", "q"}:
                    break
                print(_format_query_response(agent, question))
    return 0


def run_query(text: str, scenario: str = "daily", db_path: str = ":memory:") -> int:
    """Run a natural-language query against a patrol and format output as a colored table."""
    with SecurityAgent(db_path=db_path) as agent:
        if db_path == ":memory:" or not agent.indexer.all_frames():
            for frame in generate_scenario(scenario):
                agent.process_frame(frame)
        print(_format_query_response(agent, text))
    return 0


def run_benchmark(num_frames: int) -> int:
    """Benchmark frame ingestion throughput (frames/sec) and FTS5 query latency."""
    frames = generate_benchmark_frames(num_frames)
    with SecurityAgent(":memory:") as agent:
        t0 = time.perf_counter()
        for frame in frames:
            agent.process_frame(frame)
        ingest_elapsed = max(time.perf_counter() - t0, 1e-9)

        q0 = time.perf_counter()
        matches = agent.indexer.query_by_object("F150")
        query_ms = (time.perf_counter() - q0) * 1000.0

    fps = num_frames / ingest_elapsed
    print(f"Processed {num_frames} frames in {ingest_elapsed:.3f}s ({fps:.1f} frames/sec)")
    print(f"Query latency ('F150', {len(matches)} matches): {query_ms:.3f} ms")
    return 0


def main(argv: Sequence[str] | None = None) -> int:
    """CLI entry point."""
    parser = build_parser()
    args = parser.parse_args(argv)

    if args.command == "demo":
        return run_demo(
            args.scenario,
            db_path=args.db,
            interactive=args.interactive,
            no_interactive=args.no_interactive,
        )
    if args.command == "query":
        return run_query(args.text, scenario=args.scenario, db_path=args.db)
    if args.command == "benchmark":
        return run_benchmark(args.frames)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
