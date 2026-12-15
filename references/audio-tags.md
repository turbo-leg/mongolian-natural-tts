# ElevenLabs v4 Audio Tags, Settings & Production Patterns for Mongolian

## 1. Model & API Fundamentals

- **Models:** `eleven_v4` (recommended) and `eleven_v3` support Mongolian and inline `[audio tags]`. Older `eleven_multilingual_v2` and Flash/Turbo models do not support Mongolian well and ignore v4 tags.
- **No SSML `<break>` on v3/v4:** Control pauses with `.` and `—` only. Never use `…` or colons.
- **`language_code: "en"` payload parameter:** Passing `"language_code": "en"` in the ElevenLabs API payload (or setting a Voice Design voice's default language to English) still speaks Mongolian Cyrillic accurately and often **eliminates mispronunciations** (e.g. `анги`) and reduces synthetic accent drift. Always A/B test with and without `--language-code en` when onboarding a new voice.
- **Cross-line prosody (`previous_text` / `next_text`):** For multi-line scripts spoken by the same voice, passing the adjacent lines' clean text (without `[...]` tags) as `previous_text` and `next_text` produces smoother pitch continuity across cuts.
- **Voice Design tip (`eleven_ttv_v3`):** Provide sample text of **at least 100 characters**.

## 2. How Delivery Tags Behave

- **Syntax:** Put the tag in square brackets at the start of a line: `[excited] Тэгэхээр…`. You can also place a second tag mid-take to shift delivery (for example, when voicing a closing question + opening hook as one seamless loop take).
- **Describe vocal quality, not sound effects:** Prefer `[upbeat, slightly faster]` or `[warm, conversational]`. Action/SFX-like tags (`[sighs]`, `[facepalming]`) can trigger unwanted noises or broken cadence.
- **Never put slow/dragging tags at the start of a line:** `[slowing down]` or `[low, slow, drawn out]` at index 0 drags the entire sentence into a sluggish monotone (`core:avoid-line-initial-slow-tag`).
- **Tags are silent tokens in timestamp alignment:** They are not spoken, but they occupy ~0.1–0.2s at the start of ElevenLabs' character alignment. Any caption/video sync script **must skip tokens between `[` and `]`** (`mnspeech.strip_tags` and `scripts/tag_lab.py --with-timestamps` handle this automatically).
- **Wording beats tagging:** If a line sounds unnatural under *every* tag, rewrite the Mongolian wording instead of chasing more tags.

## 3. Tested Tag Results (ElevenLabs `eleven_v4`, stability `0.5`, similarity `0.75`)

Results vary by voice — use these as starting defaults and run a tag lab round for every new voice.

### Profile A · Narrator / Educator Voice (Clear, Warm)
*Grid-tested across hooks, explanations, and viewer questions, plus hundreds of production picks:*

| Tag | Verdict | Notes |
|---|---|---|
| `[playfully, like sharing a secret]` | **Best for hooks** | Natural, engaging opener |
| `[upbeat, slightly faster]` | **Best workhorse for body lines** | Tightens pacing (~15–20% faster than untagged; cut a 65.8s script to 57.6s with identical words) |
| `[excited]` | **Best for reveals / payoffs / CTAs** | Alternate with `[upbeat, slightly faster]` so pacing stays dynamic |
| `[chuckles]` | **Situational win** | Works cleanly when paired with an amused aside |
| *(no tag)* | Flat | Slowest and most robotic |
| `[warm, friendly teacher voice]` | Usually flat | Too sleepy for short-form hooks; occasional fit for calm parent explainers |
| `[casual, conversational, like talking to a friend]` | Flat | Under-energetic |
| `[curious]`, `[confident, clear]`, `[thoughtful]`, `[sighs]`, `[calm, clear, steady pace]` | Flat / risky | Low energy or unwanted breath artifacts |

### Profile B · Casual Youth / Dialogue Character Voice
*Tested across two-speaker dialogue scripts (student/peer defending a guess, reacting, realizing a mistake):*

| Tag | Verdict | Notes |
|---|---|---|
| `[cocky, smug, dismissive]` | **Works well** | Punchy overconfident beat |
| `[doubtful]` | **Works well** | Clean hesitation/questioning beat |
| `[disappointed, frustrated with himself]` | **Works well** | Natural realization / "oh no" payoff |
| `[fast, confident]` | **Works well** | Quick confident answer |
| `[bragging]` | **Mixed** | Works on short lines; can overshoot on long clauses |
| `[annoyed with himself, facepalming]`, `[arrogant, scoffing, overconfident]`, `[doubtful, thinking it over]` | **Rejected** | Too many competing cues — causes drift or theatrical glitches |

**Rule of thumb for multi-word tags:** 1–3 clear vocal adjectives beat long narrative stage directions.

## 4. Word-Timestamp Sync (HyperFrames, Remotion, Subtitles)

Use `/v1/text-to-speech/{voice}/with-timestamps` (built into `scripts/tag_lab.py --with-timestamps`) instead of estimating timing from character ratios:
1. Strip `[...]` tags before mapping spoken words to captions or visual cues.
2. Pad trim edges gently (~30ms lead-in, ~85ms tail) with short fades (18ms in / 45ms out) so syllables never clip.
3. Keep loudness consistent across clips (e.g., `-16 LUFS` voice, `-30 LUFS` music bed for mobile short-form video).

## 5. Seamless Voice-Bridge Loop Technique (Short-Form Video)

For looping vertical videos where the last sentence leads directly into frame 0:
1. Write the closing line and opening hook as **one continuous sentence** with a natural pause between them (optionally placing a mid-line tag at the turn):
   ```text
   [upbeat, slightly faster] Тэгэхээр заавал тус тусад нь бодох ёстой гэж үү? [playfully, like sharing a secret] Огт хэрэггүй.
   ```
2. Voice it as **one ElevenLabs take** with timestamps, normalize to lossless WAV.
3. Locate the word boundary around the split word, then **measure the actual quietest RMS window** in the WAV around that boundary (character alignment can drift ~0.05–0.1s).
4. Split at the exact frame of the quietest sample: place the second half at `t = 0` and the first half at the end of the timeline so the loop seam is acoustically invisible.

## 6. Running a Tag or Wording Audition

```bash
# 1. Dry-run first (0 credits): inspect compiled TTS, clean captions, lint warnings, and char count
python3 scripts/tag_lab.py --voice <VOICE_ID> --round examples/round-tags.json --compile --dry-run

# 2. Synthesize cached takes + clean word timestamps + comparison HTML
python3 scripts/tag_lab.py --voice <VOICE_ID> --round examples/round-tags.json --compile --with-timestamps --language-code en --out ./tag-lab

# 3. Open one-click local verdict page (saves clicks to ./tag-lab/events.jsonl)
python3 scripts/mnspeech.py review ./tag-lab
```

API key lookup order: `--key-file` → `$ELEVENLABS_API_KEY` → `~/.elevenlabs/key.txt`. Never print or commit the key.
