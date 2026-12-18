# Where Route DJ loses the phrase

16 Dec 2026 · RES-004 / E23 · Independent audio review of the 15 Dec rule-2 previews

**First priority is the choice of the musical moment.** In the clearest failure, both songs run at 109 BPM and the transition cuts through two words. Moving both cues one bar earlier fixes the sentence. The planner never considered those cues. In the best blends, an incoming instrumental is already carrying the pulse when the outgoing singer finishes. The strongest reels go further. They make the listener expect a particular word, rhythm or sound and give the next record the job of delivering it.

My recommendation is to keep the current system as a baseline and hold off on treating the critic as a musical pass. This review is one listener's judgment. The owner and collaborator still have their own listening decision.

## Three tests you can hear

Private files are in [Listening-20261216](../../../Listening-20261216/) outside the repository. Each plays the original first, one second of silence, then the experiment. Times in the following paragraphs refer to the full preview unless marked otherwise. The archived previews were reproduced exactly at 16-bit stereo before changing anything.

### 10 · After Hours → Just the Way You Are · [Listen](../../../Listening-20261216/10-AB.wav)

**Listen at 6.55 and 21.55 seconds in the comparison.** In the original, The Weeknd starts a thought and Bruno Mars appears partway through a sustained vowel. The ear gets neither the end of the first statement nor the attack that identifies the second chorus.

| Source | Estimated word span, seconds | Original cue | Test cue |
| --- | --- | ---: | ---: |
| After Hours | “myself” 167.158–167.624 | 167.44, bar 109 | 165.24, bar 108 |
| Just the Way You Are | “face” 52.872–53.899 | 53.18, bar 24 | 50.98, bar 23 |

Both cues move back 2.20 s. The first voice now finishes its repeated ending. The second gets the pickup into the chorus, and the accent on “face” still lands on the same underlying pulse relative to A. The abrupt change from dark production to bright pop remains. This isolates the phrasing improvement from taste in song pairing.

**Why it happens.** [Candidate generation](../../engine/src/rdj/planner.py#L150) admits only stored phrase and section starts. Neither test point occurred anywhere among 814 plans for this pair. Of 198 plain cuts, 190 carried `line_chopped`. No plan was free of all planner faults. Reweighting this list cannot recover either cue. The drop detector looks for an energy rise into a bar, which can place the edit after the singer has already begun.

### 07 · Heroes → Levels · [Listen](../../../Listening-20261216/07-AB.wav)

**Compare 4.71 and 29.71 seconds in the file.** The rising snare and Tove Lo's unfinished setup promise a downbeat. The lead synth arrives, but the bottom goes light. The bright percussion left after the melody fades is the opening of *Levels*. Its heavier kick arrives at 45.95 in the preview, over 15 seconds after the initial payoff.

This was the highest-scored pick (0.9094). Both tracks are 126 BPM. The critic reports median / p90 beat offsets of 0 / 20 ms. [The blend template](../../engine/src/rdj/rule2.py#L446) swaps bass halfway through 16 bars, precisely at 30.71. That removes A's bass as its drop hits. B is still in its intro.

| Preview window | Original low band | Delay only the EQ swap by 4 bars |
| --- | ---: | ---: |
| 30.71–32.62, first drop bar | −21.1 dBFS | −14.8 dBFS |
| 32.62–34.52, second bar | −19.3 | −14.0 |
| 38.33–40.24, new swap | −17.8 | −19.2 |
| 44.05–45.95, last bar before B takes over | −29.1 | −29.1 |
| 45.95–47.86, B alone | −10.8 | −10.8 |

Moving both low EQ ramps from beat −32 to −16 restores **6.3 dB** on the first bar without moving either track. It weakens a later bar and leaves the last dip intact. This is a diagnostic, not a universal later-swap rule. Audition a later B cue or shorter overlap that brings its kick to the intended payoff. Decide whether to preserve A's drop or replace it with B's.

### 16 · Chosen → Baby By Me · [Listen](../../../Listening-20261216/16-AB.wav)

**Compare 4–14 and 28–38 seconds in the file.** Two independent lines compete for attention. High-passing A makes it thinner but leaves its consonants audible. The planner marks vocals on both decks in 8/8 bars and gives vocals 0.0. The critic returns 1.0. This is a filter-fade demonstration, ranked 226th of 284 for this pair. The engine's first choice was 01.

For the test, A moves to its existing Demucs instrumental over 80 ms in the breath at preview 20.05. B's refrain becomes easy to follow. The repetitive entrance and thin bottom remain. The original's last four overlap bars measure −30.4, −30.2, −30.2 and −30.8 dBFS below 150 Hz, followed by −13.4. B's low band is held back until the last quarter beat as A is filtered away. The critic measures a bass **increase** across the exit, so it misses how long the low end has already been absent.

## Hold the songs fixed and compare with the reels

I supplied each pair to the current planner, rendered its highest-ranked `hold` plan and listened against the saved MP3. These are fresh pair tests, separate from the 16 exports. In each file the engine plays first, followed by a second of silence and the reel. Both halves measure −18 LUFS integrated. Reel times below start at zero in the source MP3. Edits, masters, tempi and available stems may differ.

| Pair and comparison | What the engine does | What makes the reel work |
| --- | --- | --- |
| [R052 · California Gurls → Good Time](../../../Listening-20261216/Reel-052-AB.wav) · reel starts at 24 s | Echo at 222.90 → 84.02. Snoop's outro gives way to a verse. Clean pulse, little conversation. | At 4–20 s the backing clears. Katy's wordless call gets answered by the group chant. The same short call recurs near 8.00, 11.76 and 15.64, while the answers change. At about 21 s the groove comes back. The audience can anticipate its part. |
| [R067 · Too Many Nights → Ransom](../../../Listening-20261216/Reel-067-AB.wav) · 25 s | Drop at 98.22 → 19.64. The rap is already well into the verse. The jump in subdivision is exposed. | Around 8–19 s, the drawn-out vowel endings leave spaces for the plucked figure. The first rap line enters as a complete unit around 19 s. R008 and R061 share this idea and may be versions of the same edit. |
| [R078 · Without You → Without You](../../../Listening-20261216/Reel-078-AB.wav) · 21 s | Drop at 75.00 → 46.60. The rising sustained note works, but the start of the answering sentence is missing. | Around 8–12 s the sung title sets up the other song's opening words. It changes singer and energy while preserving the subject. The engine gets close here. |
| [R100 · Heroes → We Found Love](../../../Listening-20261216/Reel-100-AB.wav) · 26 s | Eight-bar blend, B at 67.68, A out at 68.74. Strong result. The repeated hook rides the new backing, then Rihanna has room. | Around 4–12 s, the exposed sustained voice makes the arriving chord rhythm easy to hear. The beat reinforces the next repetition. By 21–22 s a new lead can enter. The engine has more buildup underneath, but much the same musical sequence. |
| [R107 · Heroes → Just Dance](../../../Listening-20261216/Reel-107-AB.wav) · 26 s | Echo at 83.98 → 48.42. The synth drop runs, then Gaga appears inside her chorus. At 126 → 119 BPM the current 3% overlap limit excludes a blend. | At 8–16 s the backing thins and the spoken tag slips into the held note. The incoming groove supports another *Heroes* line before Gaga's verse around 24 s. Two voices briefly coexist with distinct roles. |

**The contrast between R100 and R107 matters.** With the right backing and timing the existing blend can approximate an admired edit. Where the effect depends on stealing a short vocal response, suppressing a lead or introducing B before its downbeat, the seven existing moves leave few choices. A better song recommender alone cannot supply those actions.

## Other audible evidence from the collection

- **R016, 4–24 s and R092, 4–9 s.** A repeated “left” becomes the other singer's answer in R016. In R092, “don't stop” recurs at 4.300, 5.223, 6.146 and 7.069 s. The next record completes the command. The loop teaches the cadence before the substitution. R122 does it with the sound of a letter at 3–7 s.
- **R015, 1–13 s.** Vocal syllables turn into pitched bleeps and then the recognisable synth pattern of *Lollipop*. Strong spectral peaks near 590 and 660 Hz recur across the vocal and electronic parts. This supports the audible contour connection without establishing the key or exact technique.
- **R018, 3–21 s.** A 0.6 s fragment recurs 19 times from 3.53 to 18.95 s at roughly 0.856 s intervals. The backing builds under the fixed lyric. Around 20 s another rapper takes the same words and continues. Repetition is doing timing and lyrical work simultaneously.
- **R001, 10–22 s and R023, 30–41 s.** A fill into the *Midnight City* riff and the arrival of the *After Hours* bass respectively reward the space before them. In R001 the low band falls to −29.5 at 14–16 s and returns to −19.3 at 20–22 s. A dip can be effective when the listener knows what to follow through it.
- **R072, 42–80 s.** The repeated *Style* bridge opens into its own chorus as the broad sustained background continues. Compare 11, where the chorus ends and a new verse starts fading out before it goes anywhere. **R042, 9–26 s** gives the *Levels* figure a prominent vocal partner before the kick returns. Its high-pitched edit is a taste choice.

## Listening log for all 16 previews

Times are preview seconds. For overlaps the range is B's scheduled start through A's dry stop. For other moves it is the cut, excluding any tail. The CSV's 15 s marks the start of the rendered segment. The dry stop is `context_s − render.start_s`.

| # | Cue | Listening judgment |
| --- | --- | --- |
| 01 | 16.89 | *Chosen → Baby By Me*. Sparse guitar and snare leave the chant clear. The rhythmic change is easy to follow. The tail has little distinctive material to repeat. |
| 02 | 15.67–37.25 | *When Did You Get Hot? → Too Many Nights*. The whispered pause around 34–37 makes a good setup for the sub. The long accompaniment change under a busy verse is less convincing. The incoming bass break is present in the source. |
| 03 | 15.80 | *NASA → E.T.* The space theme works. A finishes “time” and breathes. B starts at “not,” losing the preceding pickup. The flag on A overstates the problem. |
| 04 | 16.16 | *Don't Stop Me Now → Sk8er Boi*. Guitar solo to guitar riff maintains attack and speed. The thinner new rhythm section signals a change without two singers fighting. Keep as a positive control. |
| 05 | 15.55–33.00 | *We Still Don't Trust You → Passionfruit*. One of the best. The high sustained melody sits over a syncopated pluck before Drake enters. Low band across the swap moves just −15.9 to −15.7 dBFS. The global key warning would be a poor veto. |
| 06 | 15.49 | *abcdefu → Good Days*. SZA arrives on a clear initial consonant where the spelled-out hook promises its final response. A plausible joke, abrupt change of attitude. The isolated A confirms the missing payoff even though the word alignment is unreliable here. |
| 07 | 15.48–45.95 | *Heroes → Levels*. Strong build, underweighted first drop, then another kick arrival. See EQ test. |
| 08 | 16.43 | *Pain → La La La*. The echo runs into an exposed repeated vocal. The regular snare disappears for about 15 s. A possible reset, risky for the requested hold. A's final tracked intervals have a median 0.56 s, roughly 107 BPM versus the 125.56 global tag. |
| 09 | 15.50–31.50 | *Hard Times → Take My Breath*. Strong rhythmic continuity. The bright pulse persists underneath the repeated title. The final aside disappears into the synth, then the backing gets a long runway. Keep for a gradual transition. |
| 10 | 15.55 | *After Hours → Just the Way You Are*. Both sides clipped linguistically. See cue test. |
| 11 | 15.63–35.84 | *Style → All The Stars*. The hook resolves near 25 s. A fresh verse begins over the new pulse, then fades before completing its idea. B's filtered voice is already in the original. Zero predicted clash bars still leaves an incomplete thought. |
| 12 | 16.16 | *Everybody Talks → Midnight Memories*. A guitar answer and similar backbeat carry the switch. The short exposed vocal stop belongs to B's arrangement. Effective, though the echo is less memorable than the riff. |
| 13 | 17.73 | *Secrets → No Promises*. The sweep telegraphs the change, then cuts a held syllable into the middle of “dive.” B's vocal starts about 1.3 s before the chosen hit. Audition the pickup over the sweep. Demo, ranked 25/651. |
| 14 | 18.16 | Same source cues as 01. Longer wash blurs the guitar edge beneath the chant. Little added musical information. Demo. |
| 15 | 16.89 | Same source cues as 01. The pitch fall makes the punctuation unmistakable. Prefer this for an emphatic reset, 01 for continuity. Demo. |
| 16 | 15.63–35.84 | Same songs, earlier A cue than 01. Competing words and an extended low-end gap. See stem test. Demo. |

## What to change and how to tell

1. **Give the planner more cues before training a ranker.** Try adjacent downbeats, pickups and ends of vocal phrases around each structural landmark. Check actual vocal attack and release against the stem. In [rule2.py](../../engine/src/rdj/rule2.py#L283) two adjacent vocal-active bars imply a chopped line. All 42 cuts for 03 and all 96 for 06 trigger that warning. It cannot distinguish a breath, a deliberate interruption and a severed word. Track whether an acceptable cue exists among the candidates separately from whether it wins.
2. **Score the rendered sequence.** [Groove](../../engine/src/rdj/rule2.py#L401) uses low-band level loss, and every one of these 16 plans gets 1.0. Measure drum attacks, local pulse, bass ownership, audible lead activity and phrase closure through the overlap, especially at the swap and the first two bars of the payoff. Preserve the successful 05 and R100 alongside 07 and 16. Separate a planned breakdown from a failed hold.
3. **Use local evidence for pairing.** [Vibe](../../engine/src/rdj/rule2.py#L166) is a rescaled whole-track style cosine. Add retrieval by shared words, syllable rhythm, sung contour, and a backing with space for the other lead. Test short loops, pickup entry and independent vocal control. Four of five engine-picked blends are called key clashes in the explanations, all below the 0.05 confidence needed for the planner fault. Test the actual simultaneous pitched material before blaming harmony.
4. **Keep the technical checks and evaluate musical preference independently.** [The export script](../../engine/scripts/listening_set.py#L73) retains only passes. [Critic v3](../../engine/src/rdj/critic.py#L123) checks levels, beat continuity, alignment and clipping. A 1.0 means no detected technical fault. It has no measure of lyrical completion or a satisfying answer. Run blind, order-randomized, equal-loudness comparisons with a “neither” option. Record timing, lead clarity, payoff and desire to continue separately. Keep alternate edits of the same pair together when splitting evaluation data.

## Evidence and limits

I listened to transition windows from all 16 WAVs, selected source passages, the three tests, five fresh renders and passages from 24 reels. Catalog order numbers were 001, 005, 008, 012, 015, 016, 018, 023, 031, 042, 052, 061, 067, 072, 078, 081, 092, 099, 100, 107, 112, 119, 122 and 127. Selection favored shared songs and contrasting techniques. R012 is a rapid montage and R081 includes speech and crowd noise. The collection is heterogeneous. This is neither a random sample nor a blind preference study.

The [Windows catalog](../../reels/metadata.csv) and collection agree on 141 IDs. The MP3s under WSL `~/freereign/reels/MP3` matched every code and byte count. The listening set is in `~/freereign/library/_listening/20261215`. Listening used mono 16 kHz excerpts. Measurements used original-rate audio, with stereo mean-square power after a fourth-order 150 Hz low-pass for low-band dBFS. Recurrences use normalized correlation of high-passed excerpts. Times are approximate, and correlation markers are within a sound, not necessarily its onset. No claim about stereo imaging, exact DJ controls, crowd response or a failure rate across the library follows from this test.
