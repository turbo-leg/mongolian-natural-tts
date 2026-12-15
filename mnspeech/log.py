"""Append-only event log: takes, verdicts, picks, rule decisions.

One JSON object per line. Events are never edited or deleted; a later event supersedes
an earlier one. Every event has: v (schema version), id, type, ts, by, project.
"""
import datetime
import hashlib
import json
import pathlib

SCHEMA = 1


def _hash(obj, n=12):
    blob = json.dumps(obj, ensure_ascii=False, sort_keys=True).encode('utf-8')
    return hashlib.sha1(blob).hexdigest()[:n]


def request_key(text, voice_id, model, settings=None, language_code=None, prev=None, next=None, vendor='elevenlabs'):
    """Identity of a generation request. Two takes of the same wording share it."""
    return _hash([text, voice_id, model, settings or {}, language_code, prev, next, vendor])


def take_id(req_key, attempt=1):
    """Identity of one piece of audio: the request plus which attempt it was."""
    return f'{req_key}-{attempt}'


class Log:
    def __init__(self, data_dir, project='default', by='user'):
        self.path = pathlib.Path(data_dir) / 'events.jsonl'
        self.project, self.by = project, by

    def append(self, type_, id=None, ts=None, by=None, **fields):
        """Write one event and return it. A given id is written once (safe to re-run)."""
        ts = ts or datetime.datetime.now().isoformat(timespec='seconds')
        ev = {'v': SCHEMA, 'id': id, 'type': type_, 'ts': ts, 'by': by or self.by, 'project': self.project}
        ev.update(fields)
        if not ev['id']:
            ev['id'] = f'{self.project}:{type_[0]}-{_hash([ts, fields], 10)}'
        elif ev['id'] in self._ids():
            return ev
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.path.open('a', encoding='utf-8') as f:
            f.write(json.dumps(ev, ensure_ascii=False) + '\n')
        return ev

    def events(self, type_=None):
        if not self.path.exists():
            return []
        out = []
        for line in self.path.read_text(encoding='utf-8').splitlines():
            if line.strip():
                ev = json.loads(line)
                if type_ is None or ev.get('type') == type_:
                    out.append(ev)
        return out

    def _ids(self):
        return {e['id'] for e in self.events()}

    def verdicts_by_take(self):
        """Latest verdict per take id."""
        out = {}
        for ev in self.events('verdict'):
            if ev.get('take_id'):
                out[ev['take_id']] = ev
        return out
