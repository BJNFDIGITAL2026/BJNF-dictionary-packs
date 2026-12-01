# CMU Pronouncing Dictionary (CMUdict) - provenance and licence evidence

Status (2026-12-01): **P1 VERIFIED, P2 VERIFIED, P3 PENDING (owner).** The data in this repository is still sample data: `production_ok` is false for the licence record and `production_verified` is false for the source until P3 is confirmed.

## P1 - licence text: VERIFIED (2026-12-01)
- Official upstream file: https://github.com/cmusphinx/cmudict/blob/master/LICENSE
- Result: the upstream LICENSE text **matches** `CMUDICT_LICENSE.txt` in this folder. Independently inspected by the owner on 2026-12-01, and compared byte for byte by the build on 2026-12-01 against the file at upstream commit `74790861f652b15e4ac49015a90074ad62a27690` (1754 bytes, SHA-256 `bd4ce8e44170a5f9f481310ca85c51de3c4f851a65e679b40e603b143bd3542a`; the committed copy has the same SHA-256).
- Kept intact in `CMUDICT_LICENSE.txt`: the copyright notice ("Copyright (C) 1993-2015 Carnegie Mellon University. All rights reserved."), both redistribution conditions (1. source: keep notice, conditions and disclaimer; 2. binary: reproduce them in the documentation/materials), the funding/acknowledgement paragraph and the disclaimer.
- Upstream README (same commit): "Copyright (C) 1993-2014 by Carnegie Mellon University. Use of this dictionary for any research or commercial purpose is completely unrestricted. If you make use of or redistribute this material we request that you acknowledge its origin in your descriptions." It also states that CMU does not guarantee the accuracy of the dictionary.

## P2 - source provenance: VERIFIED (2026-12-01)
- Upstream repository: https://github.com/cmusphinx/cmudict
- Retrieval: `git clone --depth 1 https://github.com/cmusphinx/cmudict.git` on 2026-12-01; HEAD = `refs/heads/master`.
- **Upstream commit:** `74790861f652b15e4ac49015a90074ad62a27690` (2025-10-24 13:40:26 -0400, Kevin Lenzo, "Merge pull request #44 from cmusphinx/kal-make-ps-dict").
- **File:** `cmudict.dict`, **3,618,488 bytes, SHA-256 `81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22`**.
- Version: upstream master at that commit. The file has no version header (older releases were numbered 0.7b). It is the **current** upstream file; the Stage 1 sample lines were first read from an older public copy (0.7b) and are now replaced by lines from this pinned file.
- All sample lines (12 pronunciations) were verified against the pinned file with `tools/verify_cmudict_samples.py` (checks the file's SHA-256 and size, every phoneme string, the line number and the line text).
- Difference found and recorded: the older copy listed `government` as `G AH1 V ER0 N M AH0 N T` only. Upstream has two pronunciations: `government` = `G AH1 V ER0 M AH0 N T` (variant 0) and `government(2)` = `G AH1 V ER0 N M AH0 N T` (variant 1). Both are kept; the Telugu entry uses variant 1, which matches the owner's spelling.
- CMUdict is **General American English**. Indian English pronunciations are handled by the separate BJNF override layer (`phonetic/overrides/en-in-bjnf/`, currently empty), which always wins over this base layer.

## P3 - commercial redistribution: PENDING (owner)
- Owner to confirm that BJNF may redistribute CMUdict-derived data commercially through the public `BJNF-dictionary-packs` repository and inside the app (the licence is BSD-style and the README says commercial use is unrestricted, on condition that the notice, conditions and disclaimer are kept). Until then `production_ok` stays false.

## Obligations when CMUdict-derived data is distributed
- Keep `CMUDICT_LICENSE.txt` with the data and include the copyright notice, the two conditions and the disclaimer in the app's legal/open-source notices (binary redistribution, condition 2).
- Acknowledge the origin of the dictionary in descriptions (upstream request).
