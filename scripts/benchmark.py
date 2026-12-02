"""Scalability benchmark for 10k-50k drone frames (indexing, query latency, bounded context)."""

import argparse
import time

from drone_agent.agent import SecurityAgent
from drone_agent.simulator import generate_benchmark_frames


def run_scalability_benchmark(num_frames: int) -> None:
    """Process num_frames synthetic frames and report throughput, query latency, and context size."""
    frames = generate_benchmark_frames(num_frames)
    with SecurityAgent(":memory:") as agent:
        t0 = time.perf_counter()
        for frame in frames:
            agent.process_frame(frame)
        total_elapsed = max(time.perf_counter() - t0, 1e-9)

        q0 = time.perf_counter()
        matches = agent.indexer.query_by_object("F150")
        query_ms = (time.perf_counter() - q0) * 1000.0

        retained = agent.context.context_size()
        max_hist = agent.context.max_history

    fps = num_frames / total_elapsed
    print(f"Frames processed : {num_frames}")
    print(f"Total index time : {total_elapsed:.3f} s ({fps:.1f} frames/sec)")
    print(f"FTS5 query ('F150', {len(matches)} matches): {query_ms:.3f} ms")
    print(f"Context window   : {retained} / {max_hist} max_history (bounded)")


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Drone Security Agent scalability benchmark.")
    parser.add_argument(
        "--frames",
        type=int,
        default=10000,
        help="Number of synthetic frames to simulate (default: 10000).",
    )
    args = parser.parse_args()
    run_scalability_benchmark(args.frames)


if __name__ == "__main__":
    main()
