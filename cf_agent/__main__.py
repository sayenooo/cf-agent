import argparse
import json
import os
import sys
from pathlib import Path
from .core import analytics, parse_problem, require_practice, statement, solve


def main():
    p = argparse.ArgumentParser(description='CF-Agent: independent practice only')
    sub = p.add_subparsers(dest='cmd', required=True)
    a = sub.add_parser('profile'); a.add_argument('handle', nargs='?', default='dearsaya')
    a = sub.add_parser('solve'); a.add_argument('url'); a.add_argument('--practice', action='store_true')
    a.add_argument('--statement-file', type=Path); a.add_argument('--model', default=os.getenv('OPENAI_MODEL'))
    a.add_argument('--language', choices=['cpp', 'kotlin'], default='cpp')
    a.add_argument('--out', type=Path, default=Path('runs'))
    a.add_argument('--prompt-only', action='store_true')
    args = p.parse_args()
    try:
        if args.cmd == 'profile':
            print(json.dumps(analytics(args.handle), indent=2)); return
        cid, index = parse_problem(args.url)
        require_practice(cid, args.practice)
        text, samples = ((args.statement_file.read_text(encoding='utf-8'), []) if args.statement_file else statement(args.url))
        if args.prompt_only:
            print('Independent practice. Explain algorithm, proof, complexity and write ' + args.language + ' code.\n' + text); return
        if not args.model:
            raise ValueError('Set OPENAI_MODEL or --model; use --prompt-only without API access.')
        result = solve(text, args.model, args.language)
        dest = args.out / f'{cid}{index}'
        dest.mkdir(parents=True, exist_ok=True)
        (dest / 'solution.json').write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding='utf-8')
        (dest / ('main.cpp' if args.language == 'cpp' else 'Main.kt')).write_text(result['code'], encoding='utf-8')
        (dest / 'samples.json').write_text(json.dumps(samples, ensure_ascii=False, indent=2), encoding='utf-8')
        print(f'Generated candidate in {dest}. Not verified by the judge.')
    except Exception as exc:
        print(f'Error: {exc}', file=sys.stderr); return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
