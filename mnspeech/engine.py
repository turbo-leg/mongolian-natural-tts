"""Rules, the written -> spoken Mongolian compiler, and pre-TTS lint.

Written line format
    [delivery tag] plain standard Mongolian {caption form|voice form} more text
    - [..]   delivery tags: sent to the voice, never shown, never rewritten by rules
    - {a|b}  a one-off choice: the caption shows a, the voice reads b; rules leave it alone

Rule kinds (open list: unknown kinds are loaded and ignored by the engine)
    respell    written -> spoken spelling. Applied by the compiler only when status is
               "active" and auto is true. Every respell is also a known voice spelling
               for the legacy spoken -> caption direction when reversible is true.
    avoid      a regex or word on the voice text that should not be sent; severity block or warn.
    structure  a built-in check, e.g. {"check": "clause_words", "max": 12}.

Scope is an open dict matched against the line's context (role, register, lang, model,
vendor, project ...). A key missing from the scope means "any". A list means "any of".
"""
import dataclasses
import hashlib
import json
import pathlib
import re

from .log import Log

TAG = re.compile(r'\[[^\]]*\]')
TOKEN = re.compile(r'(\[[^\]]*\])|\{([^|{}]*)\|([^|{}]*)\}')
LETTER = r'0-9A-Za-zА-Яа-яЁёӨөҮү'
START = rf'(?<![{LETTER}])'
END = rf'(?![{LETTER}])'


def strip_tags(text):
    """Remove [delivery tags] and collapse extra spaces."""
    return re.sub(r'\s+', ' ', TAG.sub('', text)).strip()


@dataclasses.dataclass
class Result:
    text: str            # voice text (with tags)
    caption: str         # clean on-screen text
    fired: list          # ids of the rules that changed something
    word_map: list       # [{'written': str, 'spoken': str, 'rule': id or None}] in order, tags excluded


def _capitalise_like(src, repl):
    return repl[:1].upper() + repl[1:] if src[:1].isupper() else repl


def _word_pattern(text, match):
    """Whole-word (or word-start for 'stem') pattern built from plain text: no hand-written regex."""
    body = r'\s+'.join(re.escape(w) for w in text.split())
    return re.compile(START + body + ('' if match == 'stem' else END), re.IGNORECASE)


def scope_matches(scope, ctx):
    for k, want in (scope or {}).items():
        have = (ctx or {}).get(k)
        if have is None:
            continue  # the caller did not say: do not exclude
        if have not in (want if isinstance(want, list) else [want]):
            return False
    return True


class Engine:
    def __init__(self, data_dir, project='default', rules_files=None, by='user', extra_rules=None):
        self.data_dir = pathlib.Path(data_dir)
        self.project = project
        if rules_files is not None:
            files = [pathlib.Path(p) for p in rules_files]
        else:
            files = sorted(self.data_dir.glob('rules.*.json'))
        if extra_rules:
            files.extend(pathlib.Path(p) for p in extra_rules)
        self.rules_files = files
        self.log = Log(self.data_dir, project, by)
        self.reload()

    # ------------------------------------------------------------ rules
    def reload(self):
        self.rules, self.files = [], {}
        for path in self.rules_files:
            data = json.loads(path.read_text(encoding='utf-8'))
            self.files[path] = data
            for r in data['rules']:
                r['_file'] = path
                self.rules.append(r)
        ids = [r['id'] for r in self.rules]
        dup = {i for i in ids if ids.count(i) > 1}
        if dup:
            raise ValueError(f'duplicate rule ids: {sorted(dup)}')
        for r in self.rules:
            for field in ('written', 'spoken', 'pattern'):
                v = r.get(field)
                if isinstance(v, str) and any(ord(c) < 32 for c in v):
                    raise ValueError(f'rule {r["id"]}: control character in "{field}" (a broken escape?)')
        self.rules.sort(key=lambda r: (-r.get('priority', 50), -len(r.get('written', '')), r['id']))

    def version(self):
        """Short hash of everything that can change compiler or lint output."""
        active = [{k: v for k, v in r.items() if k not in ('_file', 'evidence', 'tests', 'reason', 'source')}
                  for r in self.rules if r.get('status') == 'active']
        blob = json.dumps(active, ensure_ascii=False, sort_keys=True).encode('utf-8')
        return hashlib.sha1(blob).hexdigest()[:8]

    def rule(self, rid):
        for r in self.rules:
            if r['id'] == rid:
                return r
        raise KeyError(rid)

    def set_status(self, rid, status, note='', auto=None, severity=None):
        """Record a decision on a rule in its rules file and in the event log."""
        r = self.rule(rid)
        path = r['_file']
        before = after = None
        for raw in self.files[path]['rules']:
            if raw['id'] == rid:
                before = {'status': raw.get('status'), 'auto': raw.get('auto'), 'severity': raw.get('severity')}
                raw['status'] = status
                if auto is not None:
                    raw['auto'] = auto
                if severity is not None:
                    raw['severity'] = severity
                after = {'status': raw.get('status'), 'auto': raw.get('auto'), 'severity': raw.get('severity')}
        self._save(path)
        self.log.append('rule', rule=rid, before=before, after=after, note=note)
        self.reload()
        return after

    def _save(self, path):
        data = self.files[path]
        clean = {**data, 'rules': [{k: v for k, v in r.items() if k != '_file'} for r in data['rules']]}
        path.write_text(json.dumps(clean, ensure_ascii=False, indent=2) + '\n', encoding='utf-8')

    def _respells(self, ctx, auto_only):
        for r in self.rules:
            if r.get('kind') != 'respell' or r.get('status') != 'active':
                continue
            if auto_only and not r.get('auto'):
                continue
            if scope_matches(r.get('scope'), ctx):
                yield r

    # ------------------------------------------------------------ compile
    @staticmethod
    def caption_of(written):
        """Clean on-screen text of a written line: no tags, the caption side of every {a|b}."""
        out = TOKEN.sub(lambda m: '' if m.group(1) else m.group(2), written)
        return re.sub(r'\s+', ' ', out).strip()

    def to_spoken(self, written, ctx=None):
        ctx = ctx or {}
        # chunks: [written_text, spoken_text, rule_id, kind]; kind: tag / fixed / plain
        chunks, pos = [], 0
        for m in TOKEN.finditer(written):
            if m.start() > pos:
                chunks.append([written[pos:m.start()], written[pos:m.start()], None, 'plain'])
            if m.group(1):
                chunks.append(['', m.group(1), None, 'tag'])
            else:
                chunks.append([m.group(2), m.group(3), 'override', 'fixed'])
            pos = m.end()
        if pos < len(written):
            chunks.append([written[pos:], written[pos:], None, 'plain'])

        fired = []
        if ctx.get('lang', 'mn') == 'mn':
            for r in self._respells(ctx, auto_only=True):
                pat = _word_pattern(r['written'], r.get('match', 'word'))
                new = []
                for ch in chunks:
                    if ch[3] != 'plain':
                        new.append(ch)
                        continue
                    text, last = ch[0], 0
                    for m in pat.finditer(text):
                        if m.start() > last:
                            new.append([text[last:m.start()], text[last:m.start()], None, 'plain'])
                        new.append([m.group(0), _capitalise_like(m.group(0), r['spoken']), r['id'], 'fixed'])
                        last = m.end()
                        if r['id'] not in fired:
                            fired.append(r['id'])
                    if last < len(text):
                        new.append([text[last:], text[last:], None, 'plain'])
                chunks = new

        spoken = ''.join(ch[1] for ch in chunks)
        # word map: whitespace-delimited groups; a replaced chunk and the letters glued to it form one group
        groups, w, s, rule = [], '', '', None

        def flush():
            nonlocal w, s, rule
            if w.strip() or s.strip():
                groups.append({'written': w.strip(), 'spoken': s.strip(), 'rule': rule})
            w, s, rule = '', '', None

        for cw, cs, rid, kind in chunks:
            if kind == 'tag':
                continue
            if kind == 'fixed':
                w, s, rule = w + cw, s + cs, rid
                continue
            for part in re.split(r'(\s+)', cw):
                if part.isspace():
                    flush()
                else:
                    w, s = w + part, s + part
        flush()
        return Result(text=re.sub(r'[ \t]+', ' ', spoken).strip(), caption=self.caption_of(written), fired=fired, word_map=groups)

    def spoken_to_caption(self, spoken, ctx=None):
        """Legacy direction, for scripts written voice-text first: strip tags and restore
        standard spelling using every reversible respell (auto or not)."""
        clean = strip_tags(spoken)
        forms = []
        for r in self.rules:
            if r.get('kind') != 'respell' or r.get('status') == 'retired' or not r.get('reversible', True):
                continue
            for form in [r['spoken']] + r.get('alt', []):
                forms.append((form, r))
        forms.sort(key=lambda fr: -len(fr[0]))
        for form, r in forms:
            pat = _word_pattern(form, r.get('match', 'word'))
            clean = pat.sub(lambda m, r=r: _capitalise_like(m.group(0), r['written']), clean)
        return clean

    # ------------------------------------------------------------ lint
    def lint(self, text, ctx=None):
        """Findings for one voice text: [{'rule', 'severity', 'match', 'reason', 'suggest'}]."""
        ctx = ctx or {}
        no_tags = strip_tags(text)
        found = []
        for r in self.rules:
            if r.get('status') != 'active' or not scope_matches(r.get('scope'), ctx):
                continue
            hit = None
            if r.get('kind') == 'avoid':
                src = text if r.get('on') == 'raw' else no_tags
                if r.get('pattern'):
                    m = re.search(r['pattern'], src)
                else:
                    m = _word_pattern(r['written'], r.get('match', 'word')).search(src)
                hit = m.group(0) if m else None
            elif r.get('kind') == 'structure' and r.get('check') == 'clause_words':
                for cl in (c.strip() for c in re.split(r'[.?!—]+', no_tags)):
                    if len(cl.split()) > r.get('max', 12):
                        hit = f'{len(cl.split())} words: "{cl[:45]}..."'
                        break
            if hit:
                found.append({'rule': r['id'], 'severity': r.get('severity', 'warn'), 'match': hit,
                              'reason': r.get('reason', ''), 'suggest': r.get('suggest', '')})
        return found

    # ------------------------------------------------------------ self-test
    def run_rule_tests(self):
        """Run the tests stored on every rule. Returns a list of failure strings."""
        fails = []
        for r in self.rules:
            if r.get('status') == 'retired':
                continue
            ctx = {k: (v[0] if isinstance(v, list) else v) for k, v in (r.get('scope') or {}).items()}
            for i, t in enumerate(r.get('tests') or []):
                tag = f'{r["id"]}[{i}]'
                if r['kind'] == 'respell':
                    if 'written' in t:
                        got = self.to_spoken(t['written'], ctx).text
                        if got != t['spoken']:
                            fails.append(f'{tag}: to_spoken({t["written"]!r}) = {got!r}, want {t["spoken"]!r}')
                    if 'caption' in t:
                        got = self.spoken_to_caption(t['from_spoken'], ctx)
                        if got != t['caption']:
                            fails.append(f'{tag}: spoken_to_caption({t["from_spoken"]!r}) = {got!r}, want {t["caption"]!r}')
                elif r['kind'] in ('avoid', 'structure'):
                    hits = [f['rule'] for f in self.lint(t['text'], ctx)]
                    if t['hit'] and r['id'] not in hits:
                        fails.append(f'{tag}: expected lint hit on {t["text"]!r}')
                    if not t['hit'] and r['id'] in hits:
                        fails.append(f'{tag}: unexpected lint hit on {t["text"]!r}')
        return fails
