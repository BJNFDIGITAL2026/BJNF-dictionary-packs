# Stage 1 report (corrections A-F applied) - phonetic data schema, source/licence records, validator, Telugu samples

Branch: `feature/phonetic-transliteration`. Android repository, root `manifest.json` and `packs/`: **unchanged**. Nothing merged to `main`, nothing published.

## Status of licence/source items
| Item | Status |
|---|---|
| P1 licence text | **VERIFIED 2026-12-01** against https://github.com/cmusphinx/cmudict/blob/master/LICENSE - matches `CMUDICT_LICENSE.txt` (SHA-256 bd4ce8e44170a5f9f481310ca85c51de3c4f851a65e679b40e603b143bd3542a, 1754 bytes); also inspected by the owner |
| P2 source provenance | **VERIFIED 2026-12-01** - upstream commit `74790861f652b15e4ac49015a90074ad62a27690` (2025-10-24); `cmudict.dict` 3,618,488 bytes, SHA-256 `81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22`; retrieved by `git clone --depth 1`; all 12 sample lines verified by `tools/verify_cmudict_samples.py` |
| P3 commercial redistribution | **PENDING - owner confirmation**. Source stays `production_verified: false`, licence `production_ok: false` |

## Test results
- Unit tests: **62 tests, all pass** (`python3 -I -W error::ResourceWarning tools/tests/test_validate_phonetic.py`).
- Validator on sample data: **0 errors, 3 warnings** (licences not yet production_ok - by design).
- Validator `--production`: **73 errors** (not published, P3 pending, sources not production-verified) - correctly refuses production use.
- `verify_cmudict_samples.py` against the pinned upstream file: 12/12 entries OK.

## Provenance schema changes (correction C)
- Target spelling and English pronunciation are separate: `target_source_id`/`target_licence_id` (owner-supplied BJNF spellings, `BJNF-OWNED`, source kind `target-spelling`) and `pronunciation_source_id`/`pronunciation_licence_id` (CMUdict, source kind `pronunciation`).
- Required: `target_source_id`, `target_licence_id`. Non-acronym entries with `phonemes` must also have the pronunciation pair. Acronyms carry no pronunciation provenance.
- Validator rejects: missing provenance, a target attributed to a pronunciation source, a pronunciation attributed to `BJNF-OWNED`, unknown sources/licences, and phonemes that differ from the pinned pronunciation entry.
- Pronunciation entries now carry `source_ref` (line number and text in the pinned `cmudict.dict`).

## Acronym canonical outputs (correction D)
Exact code-point regression tests: TRS = U+0C1F U+0C40 U+0C06 U+0C30 U+0C4D **U+200C** U+0C0E U+0C38 U+0C4D; BJNF = U+0C2C U+0C40 U+0C1C U+0C47 U+0C0E U+0C28 U+0C4D **U+200C** U+0C0E U+0C2B U+0C4D; TDP = U+0C1F U+0C40 U+0C21 U+0C40 U+0C2A U+0C40 (no U+200C). No other acronym behaviour changed.

## Finding recorded in P2
Upstream has two `government` pronunciations: `G AH1 V ER0 M AH0 N T` and `government(2)` = `G AH1 V ER0 N M AH0 N T`. Both kept; the Telugu entry (గవర్నమెంట్) uses variant 2.

## Telugu sample entries (13) - `phonetic/en-to-te/1/entries.jsonl`
Telugu spellings are owner-supplied; phonemes from the pinned CMUdict lines. All `NOT NATIVE-APPROVED`.
allowed అలౌడ్, union యూనియన్, school స్కూల్, government గవర్నమెంట్, agriculture అగ్రికల్చర్, education ఎడ్యుకేషన్, health హెల్త్, computer కంప్యూటర్, phone ఫోన్, hello హలో, TRS టీఆర్‌ఎస్, BJNF బీజేఎన్‌ఎఫ్, TDP టీడీపీ.

## Notes for Stage 2 (not started)
- The current app's `TeluguAcronym.spell` yields టీఆర్ఎస్ / బీజేఎన్ఎఫ్ without U+200C; Stage 2 must change this with regression tests.
- Indian English override file is empty: no pronunciation is invented without a reviewer.

## Addendum 2026-12-01 (Stage 2 review, Part 3)
- Added `indian` (CMUdict `indian IH1 N D IY0 AH0 N`, line 59340 of the pinned file; Telugu ఇండియన్, owner-supplied) to the Telugu samples and the pronunciation samples; `union` (line 125750) was already verified. 14 Telugu entries and 13 pronunciation entries now; all still NOT NATIVE-APPROVED, source still not production-verified (P3 pending).
