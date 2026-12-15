---
name: mongolian-natural-speech-tts
description: Write, lint, compile, and audition Mongolian (Cyrillic) lines so ElevenLabs (or other TTS) voices sound like a natural native speaker instead of a textbook or translation. Covers spoken register, sentence rhythm, particles, two-track caption vs. phonetic TTS spelling, Eleven v4 audio tags, language_code tuning, word-timestamp alignment, and A/B auditions. Use whenever writing or reviewing Mongolian narration, voiceover, ad copy, short-form video scripts (HyperFrames, Remotion, Reels, Shorts), dialogue, audiobooks, or voice app prompts — or whenever a Mongolian AI voice sounds robotic, formal, or mispronounced.
---

# Mongolian Natural Speech for TTS

The main reason a Mongolian TTS voice sounds robotic is **the text, not the voice**. Textbook clauses, translated English phrasing, unrounded Cyrillic `е` stems, and Russian-accented loanwords give the model nothing natural to perform. Fix the phrasing first, compile into a **two-track** output (clean on-screen captions + ear-tested TTS text), lint before spending credits, then audition by ear.

## Workflow

1. **Pick one register and hold it:**
   - **Youth / students / tutorials:** older-sibling tone (*ах/эгч*). Drop `та` and avoid repeating `чи`; use bare imperatives with softeners (`хар даа`), topic marker `чинь`, and inclusive "let's" forms (`нэмье`, `шалгаад үзье`).
   - **Parents / general adults / formal apps:** warm, short `та` — conversational, never bureaucratic.
   - **Friends / characters / comedy:** casual `чи`, with spoken contractions allowed on the TTS track (keep captions clean).
2. **Write using the rules in `references/rules.md`.** Read it on first use in a session: it holds the 12 writing rules, phonetic respelling rules, particle budget, and red-flag calque table.
3. **Use the two-track written format** so captions stay orthographic while TTS gets phonetic guidance:
   ```text
   [excited] Ердөө арван секундэд комментод бичээд {D|Ди} хувилбарыг шалгаад үзээрэй.
   ```
   - `[...]` delivery tags: sent to ElevenLabs v4/v3, automatically stripped from captions and timestamps.
   - `{caption|voice}` inline overrides: left side renders on screen, right side goes to TTS, untouched by rules.
   - Standard Mongolian words stay clean in your source; the compiler applies ear-tested respellings (`ердөө → йөрдөө`, `секундэд → сэкундэд`, `комментод → коммэнтод`, etc.).
4. **Compile and lint offline (0 credits) before any API call:**
   ```bash
   python3 scripts/mnspeech.py compile "<written line>" --register tutor
   # Or on a whole script file (one line per line), with an optional project overlay:
   python3 scripts/mnspeech.py compile --file script.txt --rules project_rules.json --json
   ```
   Fix every `BLOCK` finding and review every `WARN` finding (`-чих-`, `…`, colons, `x-ийг`, `>12`-word clauses, standalone `-н` numbers, `зуунд хуваа-`, line-initial `[slow]` tags, etc.).
5. **Spell-check & second-reader pass:** Run a Mongolian spell checker on the **caption** track (not the phonetic TTS track). For longer or high-stakes scripts, run `prompts/fluency-review.md`.
6. **Add Eleven v4 delivery tags & API settings** (see `references/audio-tags.md`):
   - One vocal-quality tag at the start of each line matched to its job (hook, body, question, character beat). Never put `[slow]` / `[drawn out]` at the start of a line.
   - Test `"language_code": "en"` (`--language-code en`) on new voices — it often fixes mispronounced Mongolian words and reduces synthetic accent drift.
   - Use `previous_text` / `next_text` (`--context`) across sequential lines for smoother prosody.
   - For video/caption sync (HyperFrames, Remotion, subtitles), use `/with-timestamps` (`--with-timestamps`) and strip `[...]` tokens before aligning cues.
7. **Quote credits & audition by ear (never argue in text):**
   ```bash
   # Preview compiled lines, lint warnings, and exact character cost (0 credits):
   python3 scripts/tag_lab.py --voice <VOICE_ID> --round examples/round-tags.json --compile --dry-run

   # Voice only after the user approves the character count; opens local review page with --review:
   python3 scripts/tag_lab.py --voice <VOICE_ID> --round examples/round-tags.json --compile --with-timestamps --out ./tag-lab --review
   ```
   A line that sounds wrong under *every* tag has a **wording** problem — rewrite it instead of re-tagging.
8. **Native speaker overrides everything:** Rules are strong defaults, not law. When a native listener prefers another wording, theirs wins — log the verdict (`review` page) and update your project's overlay rules (`--rules`) only after explicit approval.

## Fast Self-Check (Every Line)

- **5–8 words** between `.` or `—` (never >12 words in one clause).
- **No `…` or colons** for pauses (v4 has no SSML `<break>`; use `.` and `—`).
- **No hyphenated case endings on bare Latin letters** (`x-ийг` → `x, игрек хоёрыг`).
- **Numbers spelled as words** in the right form: standalone (`хорь`, `дал`, `ная`) vs. pre-noun `-н` (`хорин хувь`, `далан градус`).
- **At most 1 end-particle per line;** `шүү` / `шүү дээ` at most once per script.
- **No passives, nominalizations, bureaucratic verbs, or English calques.**
- **Every `-чих-` form has a plain fallback** ready to audition.
- **Captions and TTS are separated:** clean standard Cyrillic on screen, phonetic respellings + tags in TTS only.

## Output Format When Writing or Rewriting Scripts

For each line provide:
1. **Original → Written (with `{caption|voice}` if needed) → Brief reason** (citing the rule). Offer two options when the choice is genuinely open.
2. A clean **two-track block** (or JSON) separating:
   - **TTS input** (compiled with tags and phonetic respellings)
   - **On-screen caption** (clean Cyrillic, zero tags)
3. **Lint output** from `scripts/mnspeech.py compile` and an estimated character count before any TTS call.

## Bundled Files

- `references/rules.md` — 12 spoken writing rules, phonetic TTS respellings, phonological traps, particle table, before/after examples.
- `references/audio-tags.md` — Eleven v4 tags across narrator & dialogue roles, `language_code: "en"`, timestamp alignment, and seamless voice-bridge loops.
- `mnspeech/` + `data/rules.core.json` — stdlib-only compiler, linter, event logger, and local verdict reviewer (`python3 scripts/mnspeech.py --help`).
- `scripts/tag_lab.py` — cached ElevenLabs audition & timestamp-manifest builder (`--compile`, `--dry-run`, `--language-code`, `--with-timestamps`, `--review`).
- `prompts/fluency-review.md` — second-reader fluency prompt.
- `examples/` — sample tag round, wording round, and project overlay rules template (`rules.project.example.json`).
