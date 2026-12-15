"""mnspeech: a written -> spoken Mongolian layer for text-to-speech.

Project-agnostic package (Python standard library only). Callers pass a data
directory containing one or more `rules.*.json` files (or use the bundled
`DEFAULT_DATA_DIR` with `rules.core.json`) and an optional per-line context dict.

    from mnspeech import Engine, DEFAULT_DATA_DIR

    eng = Engine(DEFAULT_DATA_DIR, project='my-project')
    out = eng.to_spoken('[excited] Ердөө есөн секундэд {D|Ди} гарна.', {'register': 'tutor', 'lang': 'mn'})
    out.text, out.caption, out.fired, out.word_map
    findings = eng.lint(out.text, {'register': 'tutor', 'lang': 'mn'})
    eng.log.append('take', ...)
"""
import pathlib

from .engine import Engine, Result, TAG, strip_tags  # noqa: F401
from .log import Log, request_key, take_id  # noqa: F401

DEFAULT_DATA_DIR = pathlib.Path(__file__).resolve().parents[1] / 'data'
