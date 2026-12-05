# Lyrics language survey — 2026-12-01 (E6)

Collaborator + Claude Opus 5.5, on the RTX 4060 laptop. Evidence for Decisions **Q6** (lyrics
language detection design, ENG-020). The survey only reads: no analysis results changed.

## What ran

`engine/scripts/language_survey.py` over all 1,428 MVP tracks: ~55 min, 2.3 s/track. For each
track it took up to 5 windows of 30 s, each the loudest stretch of vocals in one fifth of the song,
skipping windows below −45 dB. In each window it read Whisper large-v3's language probabilities,
computed exactly as WhisperX does. It then compared:

- **today's rule:** one language from the first 30 s, any of ~99 languages;
- **Q6 options 1+2:** the best language among an allowed set (en, tl, es, ko, ja, pt, fr) in each
  sung window, then a probability-weighted vote.

A track counts as **mixed** when at least one window is ≥ 0.6 sure of a second allowed language.

Full output: `~/freereign/library/_reports/language-survey-20261201.csv` (per track) and `.json`
(summary), on the collaborator's machine.

## Results

| | |
| --- | --- |
| Tracks with no sung window | 3 (2 of the 4 `instrumental` overrides) |
| Track languages under Q6 1+2 | en 1,338, es 37, tl 33, ko 14, fr 1, pt 1, ja 1, none 3 |
| Voted language outside the allowed set, **without** the allowed set | 1 |
| **Accuracy on the 44 `lyrics_language` overrides** (D10 labels) | **43/44**; the miss is Karencitta "BamBamBam" → pt (Cebuano isn't a Whisper language) |
| **Mixed-language tracks** | **24 (1.7%)** |
| Unlabelled tracks where Q6 1+2 disagrees with the stored lyrics | 17 |

**Mixed (24):** mostly Latin party and K-pop. Spanish/English: Pitbull ×5 (incl. "Calle Ocho",
"Rain Over Me", "Hotel Room Service" ×2), "Hey Ma", "I Like It", "Say My Name", "Instagram",
"SG", "Sexy Lady", "Bam Bam", "SAD GIRLZ LUV MONEY", "La Mamá de la Mamá", "Ayy Macarena".
Korean/English: BLACKPINK ×3, LE SSERAFIM "CRAZY", ZICO "SPOT!". Portuguese: "Danza Kuduro",
"La La La (Brasil 2014)", "São Paulo", "We Are One". Japanese/English: "Mamushi".

**Disagreements (17):** about 10 are clearly wrong stored languages that the implausible-language
check couldn't catch, because the wrong language was a plausible one:

- Tagalog songs stored as English: Up Dharma Down "Unti-Unti", I Belong to the Zoo "Sana",
  December Avenue "Huling Sandali", IV OF SPADES "Mundo"; Arthur Nery "Pagsamo" stored as pt.
- Spanish songs stored as English: "Despacito (Remix)", Daddy Yankee "Limbo" and "Rompe".
- English songs stored as another language: Sabrina Carpenter "Tears" (ja), Tyga "Ayy Macarena"
  (es).
- The rest are genuinely mixed, where either label is half right: "Calle Ocho", "I Like It",
  "Super Shy", "APT.", "SG", "La La La", "São Paulo".

## Reading

- **Q6 options 1+2 work:** 98% on the labels, and they would also fix about 10 more tracks than
  the 1 Dec overrides found. Most of the gain comes from detecting on sung windows (option 2);
  the allowed set (option 1) removes the last few.
- **Per-segment language (option 4)** matters for ~1.7% of tracks, but they're high-value
  party/club songs. Worth building, less urgent than options 1+2+3.
- Whisper can't help with Cebuano lines ("BamBamBam") in any setting.

Limits: probabilities come from 30 s windows, so a language used for a single line can be
missed. "Mixed" is a lower bound.
