# Rules for Natural Spoken Mongolian TTS

Distilled from native Mongolian script reviews, ElevenLabs v4 documentation, and hundreds of ear-tested takes across educational and dialogue audio. Treat these as strong defaults — **a native listener always overrides them**.

## Contents
1. The 12 writing rules
2. Particles & budget
3. Red-flag calques → spoken replacements
4. Phonetic TTS respellings & pronunciation traps (Two-Track Model)
5. Before and after
6. Open judgment calls to check with a native speaker

---

## 1. The 12 Writing Rules

1. **Pick one register and keep it.**
   - *Students / youth / tutorials:* older-sibling tone (*ах/эгч*). No `та`, no repeated overt `чи`. Use bare imperatives with softeners (`хар даа`), the topic marker `чинь`, and "let's" forms (`нэмье`, `шалгаад үзье`).
   - *Parents / adults / formal narration:* warm, short `та` — spoken, not official.
   - *Friends / dialogue characters / comedy:* casual `чи`.
   *Why:* `та` to a teenager sounds like an advert or machine translation; overt `чи` on every line sounds bossy.
2. **Short phrases: 5–8 words between `.` and `—` (hard ceiling ~12 words).** *Why:* TTS resets pitch and cadence at each boundary; long written clauses flatten into a monotone.
3. **Punctuation is the only pause control.** Eleven v3/v4 ignore SSML `<break>`. Use `.` or `—` for clean pauses. **Never use `…` / `...`** (sounds hesitant and glitches takes) or **colons** (choppy pacing; clock times like `19:30` are fine).
4. **Link actions with `-аад/-ээд`, not chains of `-ж`.** `орлуулаад бодвол`, not `орлуулж бодож эхэлбэл`. *Why:* `-ж` chains belong to written prose.
5. **For a live step you're demonstrating, use `-хаар/-хээр` ("when we…") rather than `-вал/-вэл` ("if…").** `наймд хуваахаар … тав гарна`. *Why:* `-вал` sounds hypothetical and textbook-like; `-хаар` feels immediate.
6. **Kill English calques:**
   - `асуулт … асууж байна` ("the question asks") → `бодлого чинь … хэд вэ л гээд байгаа юм`
   - `x, y хоёрын алийг нь ч` ("neither of") → `x, y хоёрыг тус тусад нь`
   - passives (`нэмэгдэнэ`, `солигдсон`) → active or "let's" (`нэмье`, `байраа сольсон`)
   - nominalizations (`шалгалт хийсний үр дүнд`) → verbs (`шалгаад үзэхээр`)
   - a `та / танд` for every English "you" → drop the pronoun
7. **No bureaucratic verbs.** Replace `гүйцэтгэх`, `хэрэгжүүлэх`, `тодорхойлох` with `бодох`, `олох`, `гаргах`, `хийх`.
8. **Particle budget: at most one end-particle per line.** Too few sounds cold; too many sounds nagging or folksy. Keep `шүү` / `шүү дээ` to **at most once per script**.
9. **Latin letters stay bare.** Never write `x-ийг` or `y-ийг` — the hyphen forces a pause and language switch mid-word. Put the case on a following word (`x, игрек хоёрыг`) or restructure (`x ч биш, игрек ч биш`).
10. **Keep captions in full standard Cyrillic — put phonetic respellings on the TTS track only.** Write numbers as words (`гучин нэг`, never `31`) and watch standalone vs. pre-noun `-н` forms (`хорь нэмээд` vs. `хорин хувь`; `мянга ная ч биш`, never `мянга наян ч биш`). Avoid arbitrary chat typos (`бна`, `бз`), and use only ear-tested phonetic respellings (Section 4).
11. **Spoken connectors at turns, not every line:** `За`, `Тэгэхээр`, `Одоо`, `Харин`, `Гол нь`. *(Note: standalone `За` at the start of a line can mis-stress in some voices — test or replace with `Тэгэхээр` / `Харин`.)*
12. **Questions that sound like a person:** `… гэж үү?` (really?) for a hook or loop question; `… бол?` (I wonder) for an open challenge; `… биз?` (right?) to confirm something visible. Avoid the flat `… ёстой юу?`.

---

## 2. Particles

| Particle | Job | Example | Watch out |
|---|---|---|---|
| `дээ / даа` | softens; turns an order into an invitation | Тоонуудыг нь хар даа. | On every line it sounds weary |
| `л` | "just / only" | x нэмэх y хэд вэ л гээд байгаа юм. | One per sentence |
| `ч` | "not even / neither" | x ч биш, y ч биш | Never after `-м` (`ном ч биш` clips `ч`) or hyphenated Latin |
| `биз / биз дээ` | "right?" (confirms) | Байраа сольсон байгаа биз? | Heavy fall can sound scolding |
| `юм` | explains ("the thing is") | … гээд байгаа юм. | Natural after `-ж байгаа` |
| `шүү` | "mind you" (emphasis) | … хэрэггүй шүү. | At most once per script |
| `шүү дээ` | "you know" (obvious) | Амархан шүү дээ. | More than once sounds impatient |
| `чинь` | topic on screen ("this… here") | Бодлого чинь … | Not twice in one sentence |
| `байх` | "probably" | | Never on facts or definitive steps |
| `юм шиг` | "seems like" | Хэцүү юм шиг санагдаж магадгүй. | Hooks only, not in solutions |
| `хө` | folksy "my friend" | | Avoid for young urban audiences |

---

## 3. Red-Flag Phrasings → Spoken Replacements

| Issue | Robotic / Written | Spoken |
|---|---|---|
| Calque | Асуулт чинь … асууж байна. | Бодлого чинь … хэд вэ л гээд байгаа юм. |
| Calque | x, y хоёрын алийг нь ч олох хэрэггүй. | x, y хоёрыг тус тусад нь олох хэрэггүй. |
| `-ж` chain | Шууд орлуулж бодож эхэлбэл… | Шууд орлуулаад бодвол… |
| Bureaucratic | үйлдлийг гүйцэтгэх | бодох / хийх |
| Passive | Тоонууд солигдсон байна. | Тоонууд нь байраа сольсон байна. |
| Nominalization | Шалгалт хийсний үр дүнд… | Шалгаад үзэхээр… |
| "You" calque | Та хоёр талыг нь хуваавал танд хариу гарна. | Хоёр талыг нь хуваахаар хариу нь гарна. |
| Calque | товчлолын зам | дөт зам |
| Written past | …нисэн гарав. / …бэлэглэв. | …нисээд гарлаа. / …өглөө. |
| Written condition | …сонгосон бол. | …сонгосон уу? |
| Colon list | Тоонуудыг нь хар: гурав, тав. | За, тоонуудыг нь хар даа. Гурав, тав. |

---

## 4. Phonetic TTS Respellings & Pronunciation Traps (Two-Track Model)

Modern multilingual TTS models (`eleven_v4`) sometimes default to Russian phonology or over-enunciate formal orthography on Mongolian Cyrillic. **Never corrupt your on-screen captions** — write clean standard Mongolian and compile to a separate TTS track using `scripts/mnspeech.py compile` (backed by `data/rules.core.json`) or inline `{caption|voice}` overrides.

### Auto-compiled respellings (proven across `eleven_v4`)

| Category | Standard (Caption) | TTS Spelling | Why |
|---|---|---|---|
| **Initial rounded `е-` `[jɵ]`** | `ес`, `есөн`, `есийг`, `есдүгээр`, `ердөө`, `ерөөсөө`, `ерөнхий` | `йөс`, `йөсөн`, `йөсийг`, `йөсдүгээр`, `йөрдөө`, `йөрөөсөө`, `йөрөнхий` | Voice reads initial `е-` as unrounded Russian `[je]` (*йэсөн*, *йэрдөө*) |
| **Loanword `е/о` reduction** | `километр`, `километрийн`, `секундэд`, `комментод`, `мессежээр` | `килмэтр`, `килмэтрийн`, `сэкундэд`, `коммэнтод`, `мэссэжээр` | Prevents Russian vowel reduction and accent drift *(also watch `секунд → сэкунд`, `коммент → коммэнт`, `температур → тэмпэратур`, `техник → тэхник`)* |
| **Textbook question contraction** | `бодож байна уу` | `бодожийнуу` | Full `-ж байна уу` sounds overly stiff in conversational speech |
| **Compound number stress** | `мянга ная` | `мянганая` | Two-word form mis-stresses; digits (`1080`) get mispronounced |

### Register-dependent & opt-in respellings (use `{caption|voice}` or activate in your project rules)

| Category | Standard (Caption) | TTS Spelling | Notes |
|---|---|---|---|
| **Accusative `-ийг/-ыг + нь`** | `тэмдгийг нь` | `тэмдгийн` | Avoids robotic hard velar `г` stop (`temdgiig n`) |
| **Casual teen contractions** | `байна шүү дээ`, `болоо шүү дээ` | `байншт`, `болоошт` | Casual dialogue register only (avoid in formal/parent narration) |
| **Casual `-чихсан` contraction** | `нэмчихсэн`, `мартчихсан`, `андуурчихсан`, `сольчихсон`, `бодчихсон` | `нэмцэн`, `мартцан`, `андуурцан`, `солицон`, `бодцон` | Useful when a voice mispronounces `-чих-` in casual speech |
| **Reduced medial vowel** | `тэгшитгэл` | `тэгштгэл` | Matches natural spoken elision |
| **Latin letters & acronyms** | `y`, `A`, `B`, `C`, `D`, `QR` | `игрек`, `Эй`, `Би`, `Си`, `Ди`, `кью ар` | Test plain `x` vs. `икс` on your voice (plain `x` worked where `икс` failed on `eleven_v4`) |

### Phonological & wording traps flagged by `mnspeech lint`

- **`-чих-` suffixes** (`нэмчихье`, `гарчихлаа`): frequently mispronounced by `eleven_v4`. Always prepare a plain fallback (`нэмье`, `гарлаа`) and audition.
- **Labial `-м + ч биш`** (`ном ч биш`): `eleven_v4` clips or swallows `ч`. Reword.
- **Proper-noun genitive `-ын/-ийн + ард/урд`** (`Батын ард`): slurs across the vowel boundary. Prefer `түүний урд` / `хойно`.
- **`зуунд хуваа-` vs. `зууд хуваа-`:** `зуунд` means "in the century"; dividing by 100 is `зууд хуваана`.
- **Standalone `-н` number form:** say `ная ч биш`, `дал гэж`, `хорь нэмээд` — only use `-н` (`наян`, `далан`, `хорин`) immediately before a noun.
- **Voice-specific false friends:** e.g., `тайван` can sound like "Taiwan" on some voices (use `санаа амар`), and `анги` can mispronounce unless `"language_code": "en"` is set or replaced with a synonym. Audition once per new voice.
- **Reading multiple-choice lists aloud:** spelling out `Эй, Би, Си, Ди` sequentially sounds robotic/childish when choices are already visible on screen.

---

## 5. Before and After

| Robotic (Written) | Spoken (Written Track) | Compiled TTS Track | Rules |
|---|---|---|---|
| Энэ бодлогод x, y хоёрын алийг нь ч олох хэрэггүй. | Энэ бодлого дээр x, {y\|игрек} хоёрыг тус тусад нь олох хэрэггүй. | Энэ бодлого дээр x, игрек хоёрыг тус тусад нь олох хэрэггүй. | 6, 9 |
| Шууд орлуулж бодож эхэлбэл урт, бас алдах амархан. | Шууд орлуулаад бодвол урт болно. Бас алдахад амархан. | Шууд орлуулаад бодвол урт болно. Бас алдахад амархан. | 2, 4 |
| Асуулт чинь x-ийг ч биш, y-ийг ч биш, x нэмэх y-ийг асууж байна. | Гол нь бодлого чинь x ч биш, {y\|игрек} ч биш — x нэмэх {y\|игрек} хэд вэ л гээд байгаа юм. | Гол нь бодлого чинь x ч биш, игрек ч биш — x нэмэх игрек хэд вэ л гээд байгаа юм. | 6, 9, 11 |
| Ердөө арван секундэд комментод бичээрэй. | Ердөө арван секундэд комментод бичээрэй. | Йөрдөө арван сэкундэд коммэнтод бичээрэй. | Sec 4 |
| Далан гэж бодож байна уу? | Дал гэж бодож байна уу? | Дал гэж бодожийнуу? | 10, Sec 4 |

---

## 6. Open Judgment Calls (Check With Your Native Listener)

- **`хариу` vs. `хариулт`** for a numeric answer (`хариу` is canonical for math results; some native speakers casually say `хариулт`).
- **`наймд` vs. `найманд`** for the dative of eight in speech.
- **Bare imperative + softener (`дар даа`) vs. polite `-аарай/-ээрэй` (`дараарай`)** for teens — watch out for repetition if many consecutive lines end in `-аарай`.
