"""Run C++ samples in a restricted Docker container; never run generated code on the host."""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('directory', type=Path)
    args = p.parse_args()
    source = args.directory / 'main.cpp'
    samples = json.loads((args.directory / 'samples.json').read_text(encoding='utf-8'))
    if not samples:
        raise SystemExit('No sample cases available')
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / 'main.cpp').write_bytes(source.read_bytes())
        for i, sample in enumerate(samples, 1):
            (path / 'input.txt').write_text(sample['input'], encoding='utf-8')
            cmd = ['docker', 'run', '--rm', '--network=none', '--read-only', '--cap-drop=ALL',
                   '--security-opt=no-new-privileges', '--pids-limit=64', '--memory=512m', '--cpus=1',
                   '--user=65534:65534', '--tmpfs', '/tmp:rw,exec,nosuid,size=128m',
                   '--mount', f'type=bind,source={path.resolve()},target=/src,readonly',
                   'gcc:14', 'bash', '-o', 'pipefail', '-c', 'g++ -std=c++17 -O2 /src/main.cpp -o /tmp/main && timeout 3 /tmp/main </src/input.txt | head -c 65536']
            path.chmod(0o755)
            r = subprocess.run(cmd, capture_output=True, timeout=45)
            ok = r.returncode == 0 and r.stdout.decode(errors='replace').split() == sample['output'].split()
            print(f'Sample {i}: {"PASS" if ok else "FAIL"}')
            if not ok:
                return 1
    return 0

if __name__ == '__main__':
    raise SystemExit(main())
