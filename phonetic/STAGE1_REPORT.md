# Stage 1 report - phonetic data schema, source/licence records, validator, Telugu samples

Branch: `feature/phonetic-transliteration` (this repository). Android repository: **no change in Stage 1**. Neither branch is merged to `main`.

## Result
- Unit tests: **41 tests, all pass** (`python3 -I -W error::ResourceWarning tools/tests/test_validate_phonetic.py -v`).
- Validator on the sample data: **0 errors, 3 warnings** (sample/unverified source and licences not yet production_ok - by design).
- Validator with `--production`: **38 errors** (not published, source not verified upstream, licences not production_ok) - the layer correctly refuses to be treated as production data.

## Licence evidence (CMUdict) - see licenses/phonetic/CMUDICT_NOTICE.md
- Upstream README (https://github.com/cmusphinx/cmudict): "Copyright (C) 1993-2014 by Carnegie Mellon University ... Use of this dictionary for any research or commercial purpose is completely unrestricted."
- Licence text: BSD-style (redistribution with copyright notice, conditions and disclaimer kept). Text compared word for word in two independent copies (cmudict-fast crate source on docs.rs; Hugging Face dataset copy) - identical. Kept verbatim in `licenses/phonetic/CMUDICT_LICENSE.txt`.
- Version of the sample lines: CMUdict 0.07 (`cmudict-0.7b`, 2015-07-15), read from a public copy (Hugging Face `unity/sentis-jets-text-to-speech`, `phoneme_dict.txt`, revision 61a1454e...).
- **NOT verified:** the upstream `LICENSE` and `cmudict.dict` could not be opened directly from the build environment, so the source is marked `verified_upstream: false` and the licence `production_ok: false`. Pending items P1-P3 are listed in the notice. No production use until the owner confirms them.

## Telugu sample entries (13) - `phonetic/en-to-te/1/entries.jsonl`
Telugu spellings are the owner's examples; ARPAbet phonemes come from the CMUdict sample lines. All are `owner-supplied` and `NOT NATIVE-APPROVED`.

| English | Telugu | CMUdict phonemes (verbatim line from the copy) |
|---|---|---|
| allowed | అలౌడ్ | AH0 L AW1 D |
| union | యూనియన్ | Y UW1 N Y AH0 N |
| school | స్కూల్ | S K UW1 L |
| government | గవర్నమెంట్ | G AH1 V ER0 N M AH0 N T |
| agriculture | అగ్రికల్చర్ | AE1 G R IH0 K AH2 L CH ER0 |
| education | ఎడ్యుకేషన్ | EH2 JH AH0 K EY1 SH AH0 N |
| health | హెల్త్ | HH EH1 L TH |
| computer | కంప్యూటర్ | K AH0 M P Y UW1 T ER0 |
| phone | ఫోన్ | F OW1 N |
| hello | హలో | HH AH0 L OW1 (second variant HH EH0 L OW1 also kept) |
| TRS (acronym) | టీఆర్‌ఎస్ | - |
| BJNF (acronym) | బీజేఎన్‌ఎఫ్ | - |
| TDP (acronym) | టీడీపీ | - |

## Finding for Stage 2 (condition 6 - acronym output)
The canonical form `టీఆర్‌ఎస్` contains a zero-width non-joiner (U+200C) after the final virama. The current app (`TeluguAcronym.spell`) produces `టీఆర్ఎస్` **without** U+200C for TRS, and `బీజేఎన్ఎఫ్` for BJNF (also without); TDP `టీడీపీ` already matches.
So TRS and BJNF would change in Stage 2. Per your rule the change needs a regression test and is not made now (no Android change in Stage 1). Please confirm in the Stage 2 approval that the U+200C form is wanted.

## Other notes
- Indian English override layer exists with an empty file: no Indian English pronunciation is invented without a reviewer. The validator requires `reason` and `dialect en-IN` for any override.
- The Telugu targets above were supplied by the owner, not generated; generated entries (Stage 2/3) will carry `auto-generated`.
- `schemas/*.schema.json` is JSON Schema 2020-12; a test checks it matches the validator and validates the sample data with `jsonschema` when installed.
- No CI workflow was added to this repository in Stage 1.
