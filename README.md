# mongolian-natural-tts

**Make Mongolian text-to-speech sound like a real person talking.** Spoken writing rules, an offline written→spoken compiler & linter (`mnspeech`), ear-tested ElevenLabs v4 delivery tags, and a cached audition + verdict tool — general-purpose and zero third-party dependencies (Python standard library only).

> Монгол дуу хоолойны AI-г хүн шиг ярьдаг болгох заавар ба хэрэгсэл: юу бичих, яаж бичих, ямар phonetic дүрэм ба tag ашиглах, яаж сонсож шалгах.

The usual reason a Mongolian TTS voice sounds robotic is **the text, not the voice**. Textbook clauses, translated English phrasing, unrounded Cyrillic `е` stems, and Russian-accented loanwords flatten delivery. Write clean spoken Mongolian once, compile into a **two-track** output (orthographic on-screen captions + ear-tested TTS spelling), lint offline for 0 credits, then audition by ear.

## What's inside

| Path | What it is |
|---|---|
| [`SKILL.md`](SKILL.md) | Portable agent skill (`mongolian-natural-speech-tts`) for Antigravity, Claude Code, Codex, and any `SKILL.md`-compatible agent |
| [`mnspeech/`](mnspeech) | Project-agnostic Python stdlib package: written→spoken compiler, pre-spend linter, append-only event log, and local `127.0.0.1` verdict reviewer |
| [`data/rules.core.json`](data/rules.core.json) | 42 general Mongolian TTS rules (auto respellings, phonological traps, clause-length lint) with embedded unit tests |
| [`scripts/mnspeech.py`](scripts/mnspeech.py) | CLI for `compile`, `lint`, `rules`, `test`, `review`, and rule lifecycle (`approve`/`retire`/`block`/`warn`) |
| [`scripts/tag_lab.py`](scripts/tag_lab.py) | Cached ElevenLabs audition & timestamp-manifest builder (`--compile`, `--dry-run`, `--language-code`, `--with-timestamps`, `--context`, `--review`) |
| [`references/rules.md`](references/rules.md) | 12 spoken writing rules, phonetic respellings & traps, particle budget, red-flag calques, before/after examples |
| [`references/audio-tags.md`](references/audio-tags.md) | ElevenLabs v4 tag verdicts across narrator & dialogue profiles, `language_code: "en"`, word-timestamp sync, and voice-bridge loop technique |
| [`prompts/fluency-review.md`](prompts/fluency-review.md) | Second-reader fluency review prompt |
| [`examples/`](examples) | Sample tag round, wording round, and project-overlay rules template (`rules.project.example.json`) |

## Quick start (offline, 0 credits)

Compile a written Mongolian line into **both** TTS input and clean on-screen captions, while checking for known pronunciation/pacing traps:

```bash
python3 scripts/mnspeech.py compile "[excited] Ердөө арван секундэд комментод бичээрэй."
# written: [excited] Ердөө арван секундэд комментод бичээрэй.
# tts:     [excited] Йөрдөө арван сэкундэд коммэнтод бичээрэй.
# caption: Ердөө арван секундэд комментод бичээрэй.
# fired:   core:respell-kommyentod, core:respell-syekunded, core:respell-yerduu
```

Use inline `{caption|voice}` for one-off overrides (captions show the left side; TTS speaks the right side):

```bash
python3 scripts/mnspeech.py compile "[upbeat, slightly faster] Хариулт нь {D|Ди}!"
```

Layer your own project-specific rules (brand names, domain terms, voice-specific traps) on top of the shared core without modifying `data/rules.core.json`:

```bash
python3 scripts/mnspeech.py compile --file script.txt --rules examples/rules.project.example.json --json
```

Run the test suite:

```bash
python3 -m unittest discover -s mnspeech/tests
python3 scripts/mnspeech.py test
```

## Audition, don't argue (ElevenLabs v4)

Set your API key via `ELEVENLABS_API_KEY`, `~/.elevenlabs/key.txt` (`chmod 600`), or `--key-file` (never commit keys):

```bash
# 1. Dry-run first (0 credits): preview compiled lines, lint findings, and exact character cost
python3 scripts/tag_lab.py --voice <VOICE_ID> --round examples/round-tags.json --compile --dry-run

# 2. Voice takes (cached by exact input/settings) + clean word timestamps + HTML comparison page
python3 scripts/tag_lab.py --voice <VOICE_ID> --round examples/round-tags.json --compile --with-timestamps --language-code en --out ./tag-lab

# 3. Launch local one-click verdict review page (logs verdicts to ./tag-lab/events.jsonl)
python3 scripts/mnspeech.py review ./tag-lab
```

## Use as an agent skill

Install into your agent's skills directory (for example `~/.claude/skills/`, `~/.agents/skills/`, or a project's `.agents/skills/`):

```bash
git clone https://github.com/turbo-leg/mongolian-natural-tts ~/.claude/skills/mongolian-natural-speech-tts
```

## Contributing

These are judgment calls backed by ear-tested audio, and **native Mongolian speakers always override them**. Contributions welcome:
- native corrections to a rule or example (with reason and test case);
- tag verdicts for additional voices or models (add an anonymized profile to `references/audio-tags.md` — never commit private voice IDs);
- new general `rules.core.json` entries with passing unit tests.

## Licence

Documentation and rules (`references/`, `prompts/`, `data/`, `SKILL.md`, `README.md`) are [CC BY 4.0](LICENSE-docs). Code (`mnspeech/`, `scripts/`) is [MIT](LICENSE).
