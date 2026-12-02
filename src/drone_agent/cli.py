"""Command-line interface for running drone security demos, queries, and benchmarks."""

import argparse
import time
from typing import Sequence

from drone_agent.agent import SecurityAgent
from drone_agent.simulator import generate_benchmark_frames, generate_scenario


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


def run_demo(scenario: str, db_path: str = ":memory:") -> int:
    """Run a simulated patrol scenario and print summary and alerts."""
    frames = generate_scenario(scenario)
    with SecurityAgent(db_path=db_path) as agent:
        for frame in frames:
            agent.process_frame(frame)
        print(f"Scenario: {scenario}")
        print(agent.summarize_patrol())
        if agent.alerts.alerts:
            print("Alerts:")
            for alert in agent.alerts.alerts:
                print(
                    f"  - [{alert.severity.value.upper()}] {alert.rule}: "
                    f"{alert.message} (frames={alert.frame_ids})"
                )
        else:
            print("Alerts: none")
        print("Recommendations:")
        for rec in agent.recommend_actions():
            print(f"  - {rec}")
    return 0


def run_query(text: str, scenario: str = "daily", db_path: str = ":memory:") -> int:
    """Run a natural-language query against a patrol."""
    with SecurityAgent(db_path=db_path) as agent:
        if db_path == ":memory:" or not agent.indexer.all_frames():
            for frame in generate_scenario(scenario):
                agent.process_frame(frame)
        print(agent.answer_question(text))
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
        return run_demo(args.scenario, db_path=args.db)
    if args.command == "query":
        return run_query(args.text, scenario=args.scenario, db_path=args.db)
    if args.command == "benchmark":
        return run_benchmark(args.frames)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
