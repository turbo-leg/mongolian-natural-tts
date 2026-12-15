"""Command-line interface for mnspeech.

Examples:
    python scripts/mnspeech.py compile "[excited] Ердөө арван секундэд комментод бичээрэй."
    python scripts/mnspeech.py lint "Шууд орлуулаад бодчихвол... x-ийг олно."
    python scripts/mnspeech.py rules [--all]
    python scripts/mnspeech.py test
    python scripts/mnspeech.py review ./tag-lab --port 8765
    python scripts/mnspeech.py approve <rule-id> ["note"]
"""
import argparse
import json
import pathlib
import sys

from . import DEFAULT_DATA_DIR, Engine, Log, request_key, take_id
from . import review as review_mod


def make_engine(args):
    data_dir = pathlib.Path(args.data_dir) if args.data_dir else DEFAULT_DATA_DIR
    extra = [pathlib.Path(p) for p in (args.rules or [])]
    return Engine(data_dir, project=args.project, extra_rules=extra)


def make_ctx(args):
    ctx = {'lang': args.lang, 'model': args.model, 'vendor': 'elevenlabs', 'project': args.project}
    if getattr(args, 'register', None):
        ctx['register'] = args.register
    if getattr(args, 'role', None):
        ctx['role'] = args.role
    return ctx


def cmd_compile(args):
    eng = make_engine(args)
    ctx = make_ctx(args)
    lines = _read_lines(args.text, args.file)
    results = []
    for line in lines:
        res = eng.to_spoken(line, ctx)
        findings = eng.lint(res.text, ctx)
        results.append({
            'written': line,
            'tts': res.text,
            'caption': res.caption,
            'fired': res.fired,
            'findings': findings,
        })
    if args.json:
        print(json.dumps(results if len(results) > 1 or args.file else results[0], ensure_ascii=False, indent=2))
        return 0
    for item in results:
        print(f'written: {item["written"]}')
        print(f'tts:     {item["tts"]}')
        print(f'caption: {item["caption"]}')
        if item['fired']:
            print(f'fired:   {", ".join(item["fired"])}')
        for f in item['findings']:
            print(f'  [{f["severity"].upper()}] {f["rule"]} -> "{f["match"]}" | {f["reason"]}')
            if f['suggest']:
                print(f'         fix: {f["suggest"]}')
        if len(results) > 1:
            print()
    return 1 if any(f['severity'] == 'block' for it in results for f in it['findings']) else 0


def cmd_lint(args):
    eng = make_engine(args)
    ctx = make_ctx(args)
    lines = _read_lines(args.text, args.file)
    all_findings = []
    for idx, line in enumerate(lines, 1):
        hits = eng.lint(line, ctx)
        all_findings.append({'line': idx, 'text': line, 'findings': hits})
    if args.json:
        print(json.dumps(all_findings, ensure_ascii=False, indent=2))
    else:
        total = sum(len(x['findings']) for x in all_findings)
        for item in all_findings:
            for f in item['findings']:
                prefix = f'L{item["line"]} ' if len(all_findings) > 1 else ''
                print(f'{prefix}[{f["severity"].upper()}] {f["rule"]} -> "{f["match"]}"')
                if f['reason']:
                    print(f'  why: {f["reason"]}')
                if f['suggest']:
                    print(f'  fix: {f["suggest"]}')
        if total == 0:
            print('clean: 0 findings')
    has_block = any(f['severity'] == 'block' for x in all_findings for f in x['findings'])
    return 1 if has_block else 0


def cmd_rules(args):
    eng = make_engine(args)
    rows = eng.rules if args.all else [r for r in eng.rules if r.get('status') == 'active']
    for r in rows:
        flag = 'auto' if r.get('auto') else (r.get('severity') or '')
        if r['kind'] == 'respell':
            detail = f'{r["written"]} -> {r["spoken"]}'
        elif r['kind'] == 'avoid':
            detail = r.get('written') or r.get('pattern') or ''
        else:
            detail = r.get('check') or ''
        print(f'{r["status"]:9s} {flag:5s} {r["id"]:42s} {detail}')
    print(f'{len(rows)} rules, version {eng.version()}')
    return 0


def cmd_test(args):
    eng = make_engine(args)
    fails = eng.run_rule_tests()
    if fails:
        for f in fails:
            print(f'FAIL: {f}', file=sys.stderr)
        return 1
    print(f'OK: all rule tests pass ({len(eng.rules)} rules, version {eng.version()})')
    return 0


def cmd_status(args, status=None, severity=None):
    eng = make_engine(args)
    cur = eng.rule(args.rule_id)
    new_status = status or cur['status']
    after = eng.set_status(args.rule_id, new_status, note=args.note or '', severity=severity)
    print(f'{args.rule_id} -> {after}')
    return 0


def cmd_review(args):
    folder = pathlib.Path(args.folder).resolve()
    if not folder.is_dir():
        raise SystemExit(f'Folder not found: {folder}')
    eng = make_engine(args)
    log_dir = pathlib.Path(args.log_dir).resolve() if args.log_dir else folder
    log = Log(log_dir, project=args.project)

    def groups_provider():
        items = []
        for meta_path in sorted(folder.glob('*.json')):
            if meta_path.name.endswith('manifest.json'):
                continue
            mp3 = meta_path.with_suffix('.mp3')
            if not mp3.exists():
                continue
            try:
                m = json.loads(meta_path.read_text(encoding='utf-8'))
            except ValueError:
                continue
            text = m.get('input') or m.get('text')
            if not text:
                continue
            tid = m.get('takeId') or take_id(request_key(
                text, m.get('voice') or m.get('voiceId') or '', m.get('model') or '',
                m.get('settings'), m.get('languageCode') or m.get('language_code'),
                m.get('prev'), m.get('next'),
            ))
            caption = m.get('caption') or eng.spoken_to_caption(text)
            items.append({
                'take_id': tid,
                'label': meta_path.stem,
                'text': text,
                'caption': caption,
                'audio': mp3.name,
                'written_words': m.get('written_words'),
                'meta': {'line': meta_path.stem, 'text': text},
            })
        return [{'title': f'{folder.name} · {len(items)} takes', 'note': f'Verdicts saved to {log.path}', 'items': items}]

    review_mod.serve(f'Voice review · {folder.name}', groups_provider, folder, log, port=args.port)
    return 0


def _read_lines(text, file_path):
    if file_path:
        return [l.strip() for l in pathlib.Path(file_path).read_text(encoding='utf-8').splitlines() if l.strip()]
    if text:
        return [text]
    if not sys.stdin.isatty():
        return [l.strip() for l in sys.stdin.read().splitlines() if l.strip()]
    raise SystemExit('Provide text, --file, or pipe lines via stdin.')


def main(argv=None):
    p = argparse.ArgumentParser(description='Written -> spoken Mongolian TTS compiler, linter, and verdict reviewer.')
    p.add_argument('--data-dir', help='Directory containing rules.*.json (default: bundled data/rules.core.json)')
    p.add_argument('--rules', action='append', help='Extra project overlay rules JSON file (repeatable)')
    p.add_argument('--project', default='default', help='Project name for event logging')
    p.add_argument('--lang', default='mn', help='Line language context (default: mn)')
    p.add_argument('--model', default='eleven_v4', help='TTS model context (default: eleven_v4)')
    sub = p.add_subparsers(dest='cmd', required=True)

    c = sub.add_parser('compile', help='Compile written Mongolian line(s) into TTS text + clean caption + lint findings')
    c.add_argument('text', nargs='?', help='Written line (or use --file / stdin)')
    c.add_argument('--file', help='Read one written line per line from a UTF-8 file')
    c.add_argument('--register', help='Voice register scope (e.g. tutor, parent, casual)')
    c.add_argument('--role', help='Voice role scope (optional)')
    c.add_argument('--json', action='store_true', help='Output JSON')

    l = sub.add_parser('lint', help='Lint TTS voice text for known Mongolian pronunciation/pacing traps')
    l.add_argument('text', nargs='?', help='Voice line (or use --file / stdin)')
    l.add_argument('--file', help='Read one voice line per line from a UTF-8 file')
    l.add_argument('--register', help='Voice register scope (e.g. tutor, parent, casual)')
    l.add_argument('--role', help='Voice role scope (optional)')
    l.add_argument('--json', action='store_true', help='Output JSON')

    r = sub.add_parser('rules', help='List rules and ruleset version')
    r.add_argument('--all', action='store_true', help='Include candidate and retired rules')

    sub.add_parser('test', help='Run embedded unit tests for every rule')

    rev = sub.add_parser('review', help='Serve a local 127.0.0.1 verdict page for a folder of MP3+JSON takes')
    rev.add_argument('folder', help='Folder containing <take>.mp3 and <take>.json files (e.g. tag-lab output)')
    rev.add_argument('--port', type=int, default=8765)
    rev.add_argument('--log-dir', help='Where to store events.jsonl (default: inside folder)')

    for name in ('approve', 'retire', 'block', 'warn'):
        s = sub.add_parser(name, help=f'Update a rule status/severity ({name})')
        s.add_argument('rule_id')
        s.add_argument('note', nargs='?', default='')

    args = p.parse_args(argv)
    if args.cmd == 'compile':
        return cmd_compile(args)
    if args.cmd == 'lint':
        return cmd_lint(args)
    if args.cmd == 'rules':
        return cmd_rules(args)
    if args.cmd == 'test':
        return cmd_test(args)
    if args.cmd == 'review':
        return cmd_review(args)
    if args.cmd == 'approve':
        return cmd_status(args, status='active')
    if args.cmd == 'retire':
        return cmd_status(args, status='retired')
    if args.cmd == 'block':
        return cmd_status(args, severity='block')
    if args.cmd == 'warn':
        return cmd_status(args, severity='warn')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
