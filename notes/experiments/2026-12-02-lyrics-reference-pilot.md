# Lyrics reference pilot: WhisperX transcripts vs LRCLIB (2026-12-02)

Experiment E8, for Decisions Q7 and ENG-023. Run by collaborator + Claude Opus 5.5 on the
collaborator's laptop (CPU only), after the owner confirmed the pilot in chat ("Owner confirmed,
run it").

## What ran

`engine/scripts/lyrics_reference.py` with the default sample: 50 MVP tracks with lyrics, seed 7,
quotas en 30, tl 8, es 6, ko 4, ja 1, pt 1, using the language after overrides. Each was looked up
in LRCLIB by first credited artist, title, album and Spotify length. Our transcript (all
`lyrics.json` segment text, filler included) was compared with LRCLIB's plain lyrics after
normalizing: lower case, no accents, punctuation or `[Section]` tags. About 2 minutes in total.

Reference lyrics are cached in `library/_lyrics_ref/lrclib/` (50 files, gitignored). The report
`library/_reports/lyrics-reference-20261202.csv/.json` holds numbers only.

## Results

- **Match rate: 50/50.** Every track matched on LRCLIB's exact lookup (no search fallback
  needed). Median length difference from our audio is 0 s (p75 0.3 s). All 8 OPM tracks matched.
- **Word error rate: median 0.30** (quartiles 0.20 / 0.30 / 0.48). 12 tracks are under 0.2 and 9
  are over 0.5.
- **What the errors are** (as a share of reference words, medians):
  - **substitutions 14%**: wrong words;
  - **deletions 12%**: words in the official lyrics that our transcript doesn't have at all;
  - **insertions 1%**: words we have that the reference doesn't.

  Our transcripts are ~90% as long as the reference. So the feared failure, a reference that
  shortens repeated choruses and makes us look wrong, barely shows up. The real gap is Whisper
  **skipping** lines.
- **By language** (median WER): es 0.22 (6), en 0.30 (30), tl 0.33 (8), ko 0.36 (4); ja 0.64 and
  pt 0.60 are one track each. Substitution rates are similar across languages (12–16%), except
  the pt track (42%). Music-video rips (`youtube`, 7) are no worse on substitutions than Spotify
  matches.

## The worst tracks, and why

| Track | WER | Pattern | Likely cause |
| --- | --- | --- | --- |
| Daddy Yankee "Rompe" | 0.84 | 128 of 461 words; 333 deletions | Whisper skipped most of the song (its intro is invented filler too, ENG-021) |
| El Alfa "La Mamá de la Mamá" | 0.68 | half the words missing | fast dembow rap; segments dropped |
| BTS "Boy With Luv" | 0.58 | 216 deletions | Korean + English song transcribed as one language (Q6 option 4) |
| Megan Thee Stallion "Mamushi" | 0.64 | 127 deletions | mostly English rap stored as `ja`: one language for a mixed song (Q6) |
| Shakira "La La La (Brasil 2014)" | 0.60 | 42% substitutions | stored as `pt`; the song is mostly Spanish/English (wrong language, Q6) |
| Tommy Richman "MILLION DOLLAR BABY" | 0.89 | sub 63, del 79, ins 74 (balanced) | reference and recording probably differ in arrangement or line order (version mismatch) |
| Major Lazer "Light It Up (Remix)" | 0.80 | 50 insertions, 53 subs | the reference is likely the original's text, not the remix's |

## Caveats

- **50 songs**, quota-sampled; a different seed would move medians by a few points.
- **WER counts words, and Japanese doesn't separate words with spaces**, so the `ja` figure is
  rough. Korean spacing is mostly comparable.
- **LRCLIB is user-contributed**, so some references will have errors of their own. A WER of 0.30
  is "transcript vs community lyrics", not vs ground truth.
- Matching quality was judged only by title and length; the two version mismatches above were
  spotted from the error pattern (balanced sub/del/ins), not by any check in the tool.

## What it means for Q7

- **(a) is answered:** the lyrics are about 70% right word-for-word on a typical song. Timing
  (E7) is fine; words are the weak part, mostly missed lines plus ~1 in 7 wrong words.
- **(b) looks worth it:** every sampled song had a same-length reference. Aligning the official
  text would recover both the wrong and the missing words on most songs. It needs a gate to reject
  version mismatches (e.g. high WER with balanced sub/del/ins, or low alignment scores), falling
  back to Whisper's words.
- The worst cases overlap with Q6 (wrong or single language on mixed songs) and ENG-021 (filler),
  so (b) and Q6 should ship in the same lyrics `version` bump.
