"""Host-side runner and differential testing; no candidate code executes on the host."""
import json
import subprocess
import uuid
from pathlib import Path

IMAGE = "cf-agent-testing:0.2"
MAX_CASES = 200
MAX_INPUT = 65536


class TestingError(RuntimeError):
    pass


class CompilationError(TestingError):
    pass


def language_for(path):
    try:
        return {".cpp": "cpp", ".kt": "kotlin", ".py": "python"}[Path(path).suffix.lower()]
    except KeyError:
        raise TestingError("Supported extensions: .cpp, .kt, .py") from None


def equal_tokens(actual, expected):
    return actual.split() == expected.split()


def run_batch(source, inputs, timeout=3.0, image=IMAGE):
    source = Path(source)
    if not 1 <= len(inputs) <= MAX_CASES or not 0.1 <= timeout <= 10:
        raise TestingError("Use 1–200 cases and timeout between 0.1 and 10 seconds")
    if any(not isinstance(x, str) or len(x.encode("utf-8")) > MAX_INPUT for x in inputs):
        raise TestingError("Each input must be UTF-8 text of at most 64 KiB")
    if source.stat().st_size > 256 * 1024:
        raise TestingError("Source exceeds 256 KiB")
    name = "cf-agent-" + uuid.uuid4().hex
    request = json.dumps({"language": language_for(source),
                          "source": source.read_text(encoding="utf-8"),
                          "inputs": inputs, "timeout": timeout})
    cmd = ["docker", "run", "--rm", "-i", "--name", name, "--pull=never",
           "--network=none", "--read-only", "--init", "--ipc=private", "--cap-drop=ALL", "--security-opt=no-new-privileges",
           "--pids-limit=128", "--memory=1536m", "--memory-swap=1536m", "--cpus=1",
           "--user=65534:65534", "--tmpfs", "/tmp:rw,exec,nosuid,nodev,size=256m",
           image]
    try:
        result = subprocess.run(cmd, input=request, text=True, encoding="utf-8",
                                capture_output=True, timeout=90 + len(inputs)*(timeout+1))
    except subprocess.TimeoutExpired as exc:
        try:
            subprocess.run(["docker", "rm", "-f", name], capture_output=True, timeout=15)
        except (OSError, subprocess.TimeoutExpired):
            pass
        raise TestingError("Container wall-clock timeout") from exc
    except OSError as exc:
        raise TestingError("Docker not available") from exc
    if result.returncode:
        raise TestingError("Docker runner failed: " + result.stderr[-2000:])
    try:
        report = json.loads(result.stdout)
        if report["compile"]["status"] != "OK":
            raise CompilationError("Compilation failed: " + report["compile"]["stderr"][-2000:])
        cases = report["results"]
        if len(cases) != len(inputs) or any(c["status"] not in {"OK","TLE","RE","OLE"}
                                               or not isinstance(c["stdout"], str) for c in cases):
            raise ValueError("invalid report")
        return cases
    except (KeyError, TypeError, ValueError) as exc:
        raise TestingError("Invalid container report") from exc


def compare(results, expected):
    if len(results) != len(expected):
        raise TestingError("Mismatched result count")
    return [dict(case, verdict=(case["status"] if case["status"] != "OK" else
                                "PASS" if equal_tokens(case["stdout"], answer) else "WA"))
            for case, answer in zip(results, expected)]


def save_counterexample(directory, data, expected, result, seed=None):
    directory = Path(directory)
    directory.mkdir(parents=True, exist_ok=True)
    (directory / "input.txt").write_text(data, encoding="utf-8")
    (directory / "expected.txt").write_text(expected, encoding="utf-8")
    (directory / "actual.txt").write_text(result["stdout"], encoding="utf-8")
    (directory / "report.json").write_text(json.dumps(dict(result, seed=seed), indent=2),
                                            encoding="utf-8")


def check_samples(candidate, samples, output, timeout=3, runner=run_batch):
    if not samples:
        raise TestingError("No sample cases available")
    inputs = [s["input"] for s in samples]
    expected = [s["output"] for s in samples]
    results = compare(runner(candidate, inputs, timeout), expected)
    for i, result in enumerate(results):
        if result["verdict"] != "PASS":
            save_counterexample(Path(output) / f"sample-{i+1}", inputs[i], expected[i], result)
    return results


def stress(candidate, oracle, generator, count, seed, output, timeout=3, runner=run_batch):
    if not 1 <= count <= MAX_CASES or not 0 <= seed <= 2**63-1-count:
        raise TestingError("Invalid count or seed")
    seeds = list(range(seed, seed+count))
    generated = runner(generator, [str(s)+"\n" for s in seeds], timeout)
    for s, case in zip(seeds, generated):
        if case["status"] != "OK":
            raise TestingError(f"Generator failed at seed {s}: {case['status']}")
        if not case["stdout"].strip():
            raise TestingError(f"Generator produced empty input at seed {s}")
    inputs = [c["stdout"] for c in generated]
    reference = runner(oracle, inputs, timeout)
    for s, case in zip(seeds, reference):
        if case["status"] != "OK":
            raise TestingError(f"Oracle failed at seed {s}: {case['status']}; no candidate verdict")
    expected = [c["stdout"] for c in reference]
    results = compare(runner(candidate, inputs, timeout), expected)
    for i, result in enumerate(results):
        if result["verdict"] != "PASS":
            save_counterexample(Path(output) / f"seed-{seeds[i]}", inputs[i], expected[i], result, seeds[i])
    return results
