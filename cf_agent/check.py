"""Unified C++, Kotlin and Python sample / differential testing CLI."""
import argparse
import json
from pathlib import Path
from .testing import TestingError, check_samples, stress
from .wsl_runner import trusted_runner


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path, nargs="?")
    p.add_argument("--candidate", type=Path)
    p.add_argument("--oracle", type=Path)
    p.add_argument("--generator", type=Path)
    p.add_argument("--count", type=int, default=30)
    p.add_argument("--seed", type=int, default=1)
    p.add_argument("--timeout", type=float, default=3)
    p.add_argument("--output", type=Path)
    p.add_argument("--backend",choices=["docker","wsl"],default="docker")
    p.add_argument("--trusted-code",action="store_true",help="All candidate/oracle/generator sources manually reviewed; WSL is not isolated")
    args = p.parse_args()
    try:
        options={"runner":trusted_runner(args.trusted_code)} if args.backend=="wsl" else {}
        candidate = args.candidate
        if candidate is None and args.directory:
            sources = [args.directory / name for name in ("main.cpp", "Main.kt", "main.py")
                       if (args.directory / name).is_file()]
            if len(sources) != 1:
                raise TestingError("Choose a source explicitly with --candidate")
            candidate = sources[0]
        if candidate is None:
            raise TestingError("Provide a run directory or --candidate")
        output = args.output or (args.directory or candidate.parent) / "counterexamples"
        if args.oracle or args.generator:
            if not args.oracle or not args.generator:
                raise TestingError("Stress mode requires both --oracle and --generator")
            results = stress(candidate, args.oracle, args.generator, args.count,
                             args.seed, output, args.timeout, **options)
            labels = [f"Seed {args.seed+i}" for i in range(len(results))]
        else:
            if not args.directory:
                raise TestingError("Sample mode requires a directory containing samples.json")
            samples = json.loads((args.directory / "samples.json").read_text(encoding="utf-8"))
            results = check_samples(candidate, samples, output, args.timeout, **options)
            labels = [f"Sample {i+1}" for i in range(len(results))]
        for label, result in zip(labels, results):
            print(f"{label}: {result['verdict']} ({result['elapsed_ms']} ms)")
        passed = sum(c["verdict"] == "PASS" for c in results)
        print(f"{passed}/{len(results)} passed; backend={args.backend}; local checks only, not a judge verdict.")
        if passed != len(results):
            print(f"Counterexamples: {output}")
        return 0 if passed == len(results) else 1
    except (TestingError, OSError, ValueError) as exc:
        print(f"Testing unavailable: {exc}")
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
