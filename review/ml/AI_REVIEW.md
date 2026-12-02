# Malayalam (ml) - AI review (NOT a native-speaker review)

Reviewer: Claude (AI, not a native speaker of Malayalam). Date: 2026-12-02. Reviewer type: ai.
Status: **ai-reviewed-not-native**. No word in this pack has been approved by a native speaker.

## What was checked
* Script validity for every word (automatic rules for Malayalam): no digits, URLs, mixed scripts, stray signs, repeated-letter noise, one-letter words.
* Frequency bars (corpus counts) and a second-source check (Aksharantar CC0 rows) to keep typos out of the common part.
* Reading of about 75 sampled words per language (20 from the top, 25 from the middle, 30 from the tail) at group level. This is not a word-by-word judgement.

## Findings (fairly confident)
Normal Malayalam; very long agglutinated forms are common and legitimate. Old and new chillu encodings were merged into one form. Some tail forms look chopped.

Estimated share of questionable words (wrong, chopped or misspelt) from that small sample - a rough guide, not a measurement:
* top of the list: 0-3%
* middle: 5-10%
* tail: 10-20%

## Known gaps
* No native-speaker review yet. `sample_for_native_review.tsv` is a ready sheet for a native reviewer (ok / wrong / alternate).
* Offensive words: no blocklist exists for this language, so offensive words may be present.
* The list is built from news/web text, so it reflects that register (news, sports, politics) more than everyday conversation.
