"""Run from repo root: python3 -m unittest discover -s mnspeech/tests"""
import json
import pathlib
import tempfile
import unittest

from mnspeech import DEFAULT_DATA_DIR, Engine, Log, request_key, take_id
from mnspeech.cli import main as cli_main
from mnspeech.review import record, word_indexes


def tmp_engine(rules):
    d = pathlib.Path(tempfile.mkdtemp())
    (d / 'rules.test.json').write_text(json.dumps({'rules': rules}, ensure_ascii=False), encoding='utf-8')
    return Engine(d, project='test')


RESPELL = {'id': 't:yesun', 'kind': 'respell', 'status': 'active', 'auto': True, 'scope': {'lang': 'mn'},
           'written': 'есөн', 'spoken': 'йөсөн', 'tests': [{'written': 'Есөн.', 'spoken': 'Йөсөн.'}]}


class CoreRules(unittest.TestCase):
    """Bundled general Mongolian rules: every rule's own tests must pass."""

    def test_every_rule_passes_its_tests(self):
        fails = Engine(DEFAULT_DATA_DIR, project='core').run_rule_tests()
        self.assertEqual(fails, [], '\n'.join(fails))

    def test_no_control_characters(self):
        for path in DEFAULT_DATA_DIR.glob('rules.*.json'):
            self.assertNotIn('\\u0008', path.read_text(encoding='utf-8'), f'{path.name} has a backspace (a broken \\b?)')

    def test_overlay_rules_layer_cleanly(self):
        example_overlay = pathlib.Path(__file__).resolve().parents[2] / 'examples' / 'rules.project.example.json'
        eng = Engine(DEFAULT_DATA_DIR, project='demo', extra_rules=[example_overlay])
        self.assertEqual(eng.run_rule_tests(), [])


class Compile(unittest.TestCase):
    def test_whole_word_and_case(self):
        e = tmp_engine([RESPELL])
        self.assertEqual(e.to_spoken('Есөн ном, есөнд биш.', {'lang': 'mn'}).text, 'Йөсөн ном, есөнд биш.')

    def test_tags_and_overrides_untouched(self):
        e = tmp_engine([RESPELL])
        r = e.to_spoken('[excited] есөн {есөн|ес-сөн} ном.', {'lang': 'mn'})
        self.assertEqual(r.text, '[excited] йөсөн ес-сөн ном.')
        self.assertEqual(r.caption, 'есөн есөн ном.')
        self.assertEqual([g['rule'] for g in r.word_map], ['t:yesun', 'override', None])

    def test_english_lines_pass_through(self):
        e = tmp_engine([RESPELL])
        self.assertEqual(e.to_spoken('есөн', {'lang': 'en'}).text, 'есөн')

    def test_scope_excludes_other_register(self):
        rule = {**RESPELL, 'scope': {'lang': 'mn', 'register': 'casual'}}
        e = tmp_engine([rule])
        self.assertEqual(e.to_spoken('есөн', {'lang': 'mn', 'register': 'tutor'}).text, 'есөн')
        self.assertEqual(e.to_spoken('есөн', {'lang': 'mn', 'register': 'casual'}).text, 'йөсөн')

    def test_candidate_rules_do_nothing(self):
        e = tmp_engine([{**RESPELL, 'status': 'candidate'}])
        self.assertEqual(e.to_spoken('есөн', {'lang': 'mn'}).text, 'есөн')

    def test_broken_escape_is_refused(self):
        with self.assertRaises(ValueError):
            tmp_engine([{**RESPELL, 'written': '\bесөн'}])


class Lint(unittest.TestCase):
    AVOID = {'id': 't:word', 'kind': 'avoid', 'status': 'active', 'severity': 'block', 'scope': {'lang': 'mn'},
             'written': 'анги', 'match': 'word'}

    def test_whole_word_only(self):
        e = tmp_engine([self.AVOID])
        self.assertEqual(len(e.lint('Энэ анги дүүрсэн.', {'lang': 'mn'})), 1)
        self.assertEqual(e.lint('Ангилал хийнэ.', {'lang': 'mn'}), [])

    def test_retire_and_log(self):
        e = tmp_engine([self.AVOID])
        e.set_status('t:word', 'retired', note='language_code fixed it')
        self.assertEqual(e.lint('анги', {'lang': 'mn'}), [])
        ev = e.log.events('rule')[-1]
        self.assertEqual((ev['rule'], ev['after']['status']), ('t:word', 'retired'))

    def test_cli_test_and_compile(self):
        self.assertEqual(cli_main(['test']), 0)
        self.assertEqual(cli_main(['compile', '[excited] Ердөө арван секундэд комментод бичээрэй.', '--json']), 0)


class EventLog(unittest.TestCase):
    def test_take_ids(self):
        rk = request_key('сайн', 'v', 'm', {'stability': 0.5})
        self.assertEqual(rk, request_key('сайн', 'v', 'm', {'stability': 0.5}))
        self.assertNotEqual(rk, request_key('сайн', 'v', 'm', {'stability': 0.3}))
        self.assertNotEqual(take_id(rk, 1), take_id(rk, 2))

    def test_fixed_ids_are_written_once(self):
        log = Log(tempfile.mkdtemp(), 'test')
        log.append('take', id='x:1', text='a')
        log.append('take', id='x:1', text='a')
        self.assertEqual(len(log.events()), 1)

    def test_click_records_both_spellings(self):
        log = Log(tempfile.mkdtemp(), 'test')
        record(log, {'take_id': 't1', 'verdict': 'off', 'reason': 'mispronounced', 'word_index': 0, 'word': 'Йөсөн,'}, ['Есөн'])
        record(log, {'take_id': 't1', 'verdict': 'good'})
        latest = log.verdicts_by_take()['t1']
        self.assertEqual(latest['verdict'], 'good')
        first = log.events('verdict')[0]['word']
        self.assertEqual(first, {'index': 0, 'spoken': 'Йөсөн', 'written': 'Есөн'})

    def test_click_records_several_words(self):
        log = Log(tempfile.mkdtemp(), 'test')
        ev = record(log, {'take_id': 't1', 'verdict': 'off', 'word_indexes': [0, 2], 'words': ['Йөсөн,', 'зуу!']}, ['Есөн', 'мянга', 'зуу'])
        self.assertEqual(ev['words'], [{'index': 0, 'spoken': 'Йөсөн', 'written': 'Есөн'}, {'index': 2, 'spoken': 'зуу', 'written': 'зуу'}])
        self.assertEqual(ev['word'], ev['words'][0])
        self.assertEqual(word_indexes(ev), [0, 2])
        self.assertEqual(word_indexes({'word': {'index': 3, 'spoken': 'x'}}), [3])
        cleared = record(log, {'take_id': 't1', 'verdict': 'off', 'word_indexes': [], 'words': []})
        self.assertIsNone(cleared['word'])
        self.assertEqual(word_indexes(cleared), [])


if __name__ == '__main__':
    unittest.main()
