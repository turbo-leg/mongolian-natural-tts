#!/usr/bin/env python3
"""Voice lines x delivery tags with ElevenLabs and build an HTML comparison page.

Examples:
    python3 scripts/tag_lab.py --voice <VOICE_ID> --round examples/round-tags.json --compile --dry-run
    python3 scripts/tag_lab.py --voice <VOICE_ID> --round examples/round-tags.json --compile --out ./tag-lab
    python3 scripts/tag_lab.py --voice <VOICE_ID> --round examples/round-tags.json --compile --with-timestamps --language-code en --out ./tag-lab
    python3 scripts/tag_lab.py --voice <VOICE_ID> --round examples/round-tags.json --compile --out ./tag-lab --review

Round JSON format:
    {"lines": {"id": "written or spoken line", ...}, "tags": [["id", "[tag]" or ""], ...]}

Key lookup order (never printed or logged):
    1. --key-file <path>
    2. $ELEVENLABS_API_KEY
    3. ~/.elevenlabs/key.txt

Takes are cached by exact request (text, voice, model, settings, language_code,
timestamps mode, previous_text, next_text), so re-running only pays for new takes.
"""
import argparse
import base64
import html
import json
import os
import pathlib
import re
import sys
import time
import urllib.error
import urllib.request

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
from mnspeech import DEFAULT_DATA_DIR, Engine, Log, request_key, strip_tags, take_id  # noqa: E402
from mnspeech import review as review_mod  # noqa: E402


def api_key(path):
    if path:
        return pathlib.Path(path).expanduser().read_text(encoding='utf-8').strip()
    env_key = os.environ.get('ELEVENLABS_API_KEY', '').strip()
    if env_key:
        return env_key
    default_file = pathlib.Path.home() / '.elevenlabs' / 'key.txt'
    if default_file.exists():
        return default_file.read_text(encoding='utf-8').strip()
    raise SystemExit('No ElevenLabs API key found. Set ELEVENLABS_API_KEY, create ~/.elevenlabs/key.txt, or pass --key-file.')


def words_from_alignment(alignment):
    """Build clean word timestamps from ElevenLabs character alignment, skipping [delivery tags]."""
    chars = alignment.get('characters') or []
    starts = alignment.get('character_start_times_seconds') or []
    ends = alignment.get('character_end_times_seconds') or []
    raw_words, cur, t0, t1 = [], '', None, None
    for c, s, e in zip(chars, starts, ends):
        if c.isspace():
            if cur:
                raw_words.append((cur, t0, t1))
            cur, t0 = '', None
            continue
        if t0 is None:
            t0 = s
        cur += c
        t1 = e
    if cur:
        raw_words.append((cur, t0, t1))

    out, in_tag = [], False
    for w, s, e in raw_words:
        if w.startswith('[') or in_tag:
            in_tag = not w.endswith(']')
            continue
        clean = re.sub(r'[^\wА-Яа-яЁёӨөҮү-]', '', w)
        if clean:
            out.append({'word': clean, 'start': round(s, 3), 'end': round(e, 3)})
    return out


def api_call(url, payload, key, accept='application/json', timeout=120, tries=4):
    for attempt in range(tries):
        req = urllib.request.Request(
            url,
            data=json.dumps(payload).encode('utf-8'),
            headers={'xi-api-key': key, 'Content-Type': 'application/json', 'Accept': accept},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except urllib.error.HTTPError as exc:
            body = exc.read().decode('utf-8', 'replace').replace(key, '[REDACTED]')
            if exc.code == 429 and attempt < tries - 1:
                wait = 10 * (attempt + 1)
                print(f'  rate-limited (429), retrying in {wait}s...', flush=True)
                time.sleep(wait)
                continue
            raise SystemExit(f'ElevenLabs HTTP {exc.code}: {body[:400]}')
    raise SystemExit('ElevenLabs request failed after retries')


def is_cached(audio, meta, expected):
    if not (audio.exists() and meta.exists()):
        return False
    try:
        cached = json.loads(meta.read_text(encoding='utf-8'))
    except ValueError:
        return False
    for k, v in expected.items():
        if cached.get(k) != v:
            return False
    if expected.get('with_timestamps') and 'words' not in cached:
        return False
    return True


def synth(out, take, text, caption, written_words, args, key, prev_text=None, next_text=None):
    audio, meta = out / f'{take}.mp3', out / f'{take}.json'
    settings = {'stability': args.stability, 'similarity_boost': args.similarity}
    if args.style is not None:
        settings['style'] = args.style
    expected = {
        'input': text,
        'voice': args.voice,
        'model': args.model,
        'settings': settings,
        'language_code': args.language_code,
        'with_timestamps': args.with_timestamps,
        'prev': prev_text,
        'next': next_text,
    }
    if is_cached(audio, meta, expected):
        return json.loads(meta.read_text(encoding='utf-8')), True

    payload = {'text': text, 'model_id': args.model, 'voice_settings': settings}
    if args.language_code:
        payload['language_code'] = args.language_code
    if prev_text:
        payload['previous_text'] = prev_text
    if next_text:
        payload['next_text'] = next_text

    rk = request_key(text, args.voice, args.model, settings, args.language_code, prev_text, next_text)
    tid = take_id(rk)
    record = {**expected, 'caption': caption, 'written_words': written_words, 'requestKey': rk, 'takeId': tid}

    if args.with_timestamps:
        url = f'https://api.elevenlabs.io/v1/text-to-speech/{args.voice}/with-timestamps?output_format={args.output_format}'
        resp = json.loads(api_call(url, payload, key, accept='application/json').decode('utf-8'))
        audio.write_bytes(base64.b64decode(resp['audio_base64']))
        alignment = resp.get('normalized_alignment') or resp.get('alignment') or {}
        record['alignment'] = alignment
        record['words'] = words_from_alignment(alignment)
    else:
        url = f'https://api.elevenlabs.io/v1/text-to-speech/{args.voice}?output_format={args.output_format}'
        audio.write_bytes(api_call(url, payload, key, accept='audio/mpeg'))

    meta.write_text(json.dumps(record, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')
    print(f'  voiced {take} ({len(text)} chars)', flush=True)
    return record, False


def page(lines, captions, tags, title):
    head = ''.join(f'<th class="h">{html.escape(t)}<br><code>{html.escape(g) or "—"}</code></th>' for t, g in tags)
    rows = []
    for lid, text in lines.items():
        cap = captions.get(lid)
        cap_note = f'<div class="cap">caption: {html.escape(cap)}</div>' if cap and cap != strip_tags(text) else ''
        cells = ''.join(
            f'<td><div class="t">{html.escape(tid)}</div>'
            f'<audio controls preload="none" src="{html.escape(lid)}-{html.escape(tid)}.mp3"></audio></td>'
            for tid, _ in tags
        )
        rows.append(f'<tr><th><b>{html.escape(lid)}</b><br><span>{html.escape(text)}</span>{cap_note}</th>{cells}</tr>')
    return f'''<!doctype html><html><head><meta charset="utf-8"><title>{html.escape(title)}</title><style>
body{{margin:0;background:#F7F6F2;color:#1A2433;font-family:Inter,system-ui,Arial,sans-serif}}main{{padding:32px 20px}}h1{{font:34px Georgia,serif;margin:0 0 6px}}
table{{border-collapse:collapse;width:100%}}th,td{{border-top:2px solid #1A2433;padding:10px 8px;vertical-align:top;text-align:left}}
th span{{font-weight:400;font-size:14px}}.cap{{font-size:12px;color:#52647A;margin-top:4px}}th.h{{font-size:13px}}
code{{font-size:11px;color:#D9534F}}.t{{font-size:12px;margin-bottom:4px}}audio{{width:160px}}div.w{{overflow-x:auto}}
</style></head><body><main><h1>{html.escape(title)}</h1>
<p>Same voice and settings; only the tag or wording changes. Pick one per row, and note any take that broke (sound effect, accent drift, English creeping in, wrong stress). For one-click verdict logging, run <code>python3 scripts/mnspeech.py review &lt;out-dir&gt;</code>.</p>
<div class="w"><table><tr><th>line</th>{head}</tr>{"".join(rows)}</table></div></main>
<script>document.querySelectorAll('audio').forEach(a=>a.onplay=()=>document.querySelectorAll('audio').forEach(o=>{{if(o!==a)o.pause()}}))</script></body></html>'''


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument('--voice', required=True, help='ElevenLabs voice ID')
    p.add_argument('--round', required=True, help='JSON file with "lines" and "tags"')
    p.add_argument('--out', default='tag-lab', help='Output folder for MP3s, metadata JSON, and index.html')
    p.add_argument('--model', default='eleven_v4')
    p.add_argument('--stability', type=float, default=0.5)
    p.add_argument('--similarity', type=float, default=0.75)
    p.add_argument('--style', type=float, default=None, help='Optional ElevenLabs style setting (e.g. 0.15)')
    p.add_argument('--language-code', default=None, help='Optional ISO language_code override (e.g. en)')
    p.add_argument('--output-format', default='mp3_44100_128', help='ElevenLabs output_format (default: mp3_44100_128)')
    p.add_argument('--with-timestamps', action='store_true', help='Use /with-timestamps and save clean word timings')
    p.add_argument('--context', action='store_true', help='Pass previous_text/next_text from adjacent lines in round.json')
    p.add_argument('--compile', action='store_true', help='Compile lines through mnspeech rules (written -> spoken + caption) and lint before sending')
    p.add_argument('--rules', action='append', help='Extra project overlay rules JSON file (used with --compile)')
    p.add_argument('--register', default=None, help='Register context for --compile (e.g. tutor, parent, casual)')
    p.add_argument('--force', action='store_true', help='Proceed even if a block-severity lint rule fires')
    p.add_argument('--dry-run', action='store_true', help='Preview compiled lines, lint findings, and character cost without calling ElevenLabs')
    p.add_argument('--key-file', help='Path to API key file (else $ELEVENLABS_API_KEY, else ~/.elevenlabs/key.txt)')
    p.add_argument('--review', action='store_true', help='Launch local 127.0.0.1 verdict review page after synthesis')
    p.add_argument('--port', type=int, default=8765, help='Port for --review server (default: 8765)')
    args = p.parse_args(argv)

    r = json.loads(pathlib.Path(args.round).read_text(encoding='utf-8'))
    raw_lines = r['lines']
    tags = [tuple(t) for t in r['tags']]
    out = pathlib.Path(args.out)

    eng = Engine(DEFAULT_DATA_DIR, project='tag-lab', extra_rules=args.rules) if args.compile else None
    ctx = {'lang': 'mn', 'model': args.model, 'vendor': 'elevenlabs'}
    if args.register:
        ctx['register'] = args.register

    compiled_lines, captions, written_words_map = {}, {}, {}
    blocked = False
    for lid, text in raw_lines.items():
        if eng:
            res = eng.to_spoken(text, ctx)
            compiled_lines[lid] = res.text
            captions[lid] = res.caption
            written_words_map[lid] = [g['written'] for g in res.word_map]
            if res.fired:
                print(f'compile [{lid}]: {", ".join(res.fired)}')
        else:
            compiled_lines[lid] = text
            captions[lid] = strip_tags(text)
            written_words_map[lid] = None

    plan = []
    line_ids = list(compiled_lines.keys())
    for idx, lid in enumerate(line_ids):
        base_text = compiled_lines[lid]
        prev_txt = strip_tags(compiled_lines[line_ids[idx - 1]]) if args.context and idx > 0 else None
        next_txt = strip_tags(compiled_lines[line_ids[idx + 1]]) if args.context and idx + 1 < len(line_ids) else None
        for tid, tag in tags:
            full_text = f'{tag} {base_text}'.strip()
            findings = eng.lint(full_text, ctx) if eng else []
            for f in findings:
                print(f'  [{f["severity"].upper()}] {lid}-{tid} {f["rule"]} -> "{f["match"]}" | {f["reason"]}')
                if f['severity'] == 'block':
                    blocked = True
            plan.append((lid, tid, full_text, captions[lid], written_words_map[lid], prev_txt, next_txt))

    if blocked and not args.force:
        raise SystemExit('Blocked by active lint rule(s). Fix the lines or pass --force.')

    settings = {'stability': args.stability, 'similarity_boost': args.similarity}
    if args.style is not None:
        settings['style'] = args.style

    new_chars, cached_count = 0, 0
    for lid, tid, full_text, cap, _, prev_txt, next_txt in plan:
        take = f'{lid}-{tid}'
        expected = {
            'input': full_text, 'voice': args.voice, 'model': args.model, 'settings': settings,
            'language_code': args.language_code, 'with_timestamps': args.with_timestamps,
            'prev': prev_txt, 'next': next_txt,
        }
        if is_cached(out / f'{take}.mp3', out / f'{take}.json', expected):
            cached_count += 1
            status = 'cached'
        else:
            new_chars += len(full_text)
            status = f'NEW ({len(full_text)} chars)'
        if args.dry_run:
            print(f'  {take:20s} [{status}] {full_text}')
            if cap != strip_tags(full_text):
                print(f'  {"":20s}  caption: {cap}')

    if args.dry_run:
        print(f'\nDry run: {len(plan)} takes ({cached_count} cached, {len(plan) - cached_count} new, ~{new_chars} chars to bill). No API call made.')
        return 0

    out.mkdir(parents=True, exist_ok=True)
    key = api_key(args.key_file)
    manifest_takes = []
    for lid, tid, full_text, cap, wwords, prev_txt, next_txt in plan:
        take = f'{lid}-{tid}'
        rec, was_cached = synth(out, take, full_text, cap, wwords, args, key, prev_txt, next_txt)
        entry = {'id': take, 'line': lid, 'tag': tid, 'file': f'{take}.mp3', 'tts': full_text, 'caption': cap, 'cached': was_cached}
        if 'words' in rec:
            entry['words'] = rec['words']
        manifest_takes.append(entry)

    (out / 'manifest.json').write_text(
        json.dumps({'voice': args.voice, 'model': args.model, 'language_code': args.language_code, 'takes': manifest_takes}, ensure_ascii=False, indent=2) + '\n',
        encoding='utf-8',
    )
    (out / 'index.html').write_text(
        page(compiled_lines, captions, tags, f'Tag lab · {args.model}' + (f' · lang={args.language_code}' if args.language_code else '')),
        encoding='utf-8',
    )
    print(f'{len(plan)} takes ({len(plan) - cached_count} new, ~{new_chars} chars) -> {out / "index.html"}')

    if args.review:
        log = Log(out, project='tag-lab')
        items = [
            {
                'take_id': json.loads((out / f'{t["id"]}.json').read_text(encoding='utf-8'))['takeId'],
                'label': t['id'],
                'text': t['tts'],
                'caption': t['caption'],
                'audio': t['file'],
                'written_words': written_words_map.get(t['line']),
                'meta': {'line': t['line'], 'text': t['tts']},
            }
            for t in manifest_takes
        ]
        review_mod.serve(f'Voice review · {out.name}', lambda: [{'title': f'{out.name} · {len(items)} takes', 'note': '', 'items': items}], out, log, port=args.port)
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
