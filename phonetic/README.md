# BJNF phonetic transliteration data layer (English word -> Indian script by pronunciation)

This is **not translation**: `school` becomes `స్కూల్`, never `పాఠశాల`. Stage 1 contains the schema, source/licence records, the validator and Telugu **sample** entries only.
Nothing here is published to the app: the root `manifest.json` (word packs, schema 1) and `packs/` are untouched, and this folder has its own `manifest.json` with `publish: false`.

| Path | Purpose |
|---|---|
| `manifest.json` | datasets and pronunciation layers of this layer (sha256 + bytes of every file; a published version is never edited, raise the version) |
| `sources.json`, `licences.json` | where every entry came from and under which licence; two source kinds: `pronunciation` (English phonemes, CMUdict pinned to an upstream commit + SHA-256) and `target-spelling` (owner-supplied BJNF spellings). `production_verified`/`production_ok` must be true before production |
| `en-to-<code>/<version>/entries.jsonl` | target-script spellings, one JSON object per line (`schemas/phonetic-entry.schema.json`) |
| `pronunciations/en-us-cmudict/<version>/` | base layer: General American pronunciations from CMUdict (ARPAbet), with the source line kept as evidence |
| `overrides/en-in-bjnf/<version>/` | BJNF Indian English overrides; an override always wins over the base layer; every override needs a reason |
| `blocklist/known_translations.tsv` | meaning-translations that must never appear as a phonetic target |
| `../licenses/phonetic/` | licence text and provenance notes (CMUdict notice must stay with the data) |
| `../review/phonetic/<code>/review_sheet.tsv` | native-speaker review sheet |

Rules enforced by `tools/validate_phonetic.py`: 22 scheduled-language codes only; target must be in that language's script (Latin letters rejected); NFC; key = lower-cased input;
acronyms are 2-8 capitals and stay separate; no meaning translations (blocklist); unknown source or licence = quarantined (error); non-commercial licences refused;
`NATIVE-APPROVED` needs a named reviewer and date and is never allowed on `auto-generated` entries; sample/unverified sources are warnings, and errors with `--production`.

Provenance is split: every entry has `target_source_id`/`target_licence_id` (who supplied the target spelling: owner examples = `BJNF-OWNED`) and, for non-acronyms, `pronunciation_source_id`/`pronunciation_licence_id` (CMUdict). The validator rejects missing, wrongly-kinded or cross-attributed provenance, and cross-checks `phonemes` against the pronunciation layer.
Acronym canonical outputs are pinned by regression tests (TRS `టీఆర్\u200cఎస్`, BJNF `బీజేఎన్\u200cఎఫ్`, TDP `టీడీపీ`; U+200C after the virama of TRS and BJNF).

Run: `python3 tools/validate_phonetic.py`, `python3 -I tools/tests/test_validate_phonetic.py -v`, and `python3 tools/verify_cmudict_samples.py --cmudict <path to upstream cmudict.dict>`.

