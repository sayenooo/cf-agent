"""Container entrypoint. Do not run this directly on the host."""
import json
import os
import resource
import signal
import subprocess
import tempfile
import time
from pathlib import Path

CAP = 65536
LANGUAGES = {
    "cpp": ("main.cpp", ["g++", "-std=c++17", "-O2", "main.cpp", "-o", "program"], ["./program"]),
    "kotlin": ("Main.kt", ["kotlinc", "Main.kt", "-include-runtime", "-d", "program.jar"], ["java", "-Xmx256m", "-jar", "program.jar"]),
    "python": ("main.py", ["python3", "-m", "py_compile", "main.py"], ["python3", "main.py"]),
}


def cap_files():
    resource.setrlimit(resource.RLIMIT_FSIZE, (CAP + 1, CAP + 1))


def execute(command, cwd, data, timeout, compile_step=False):
    with tempfile.TemporaryFile() as stdout, tempfile.TemporaryFile() as stderr:
        started = time.monotonic()
        proc = subprocess.Popen(command, cwd=cwd, stdin=subprocess.PIPE, stdout=stdout,
                                stderr=stderr, start_new_session=True,
                                preexec_fn=None if compile_step else cap_files)
        timed_out = False
        try:
            proc.communicate(data.encode("utf-8"), timeout=timeout)
        except subprocess.TimeoutExpired:
            timed_out = True
        finally:
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            proc.wait()
        stdout.seek(0)
        stderr.seek(0)
        out, err = stdout.read(CAP + 1), stderr.read(CAP + 1)
        status = ("TLE" if timed_out else "OLE" if len(out) > CAP or len(err) > CAP
                  or proc.returncode == -signal.SIGXFSZ else "RE" if proc.returncode else "OK")
        return {"status": status, "stdout": out[:CAP].decode("utf-8", errors="replace"),
                "stderr": err[:CAP].decode("utf-8", errors="replace"),
                "elapsed_ms": round((time.monotonic()-started)*1000), "returncode": proc.returncode}


def main():
    import sys
    request = json.load(sys.stdin)
    filename, compiler, command = LANGUAGES[request["language"]]
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / filename).write_text(request["source"], encoding="utf-8")
        compilation = execute(compiler, tmp, "", 60, compile_step=True)
        results = []
        if compilation["status"] == "OK":
            for data in request["inputs"]:
                results.append(execute(command, tmp, data, request["timeout"]))
        print(json.dumps({"compile": compilation, "results": results}, ensure_ascii=True))


if __name__ == "__main__":
    main()
