# CMU Pronouncing Dictionary (CMUdict) - provenance and licence evidence

Status: **LICENCE TEXT NOT YET CONFIRMED AT THE UPSTREAM REPOSITORY. Sample data only. Do not publish a production phonetic pack from this source until the owner confirms the items marked PENDING below.**

## Upstream
- Project: CMU Pronouncing Dictionary, Speech Group, School of Computer Science, Carnegie Mellon University.
- Upstream repository: https://github.com/cmusphinx/cmudict (public, master branch; README states "Copyright (C) 1993-2014 by Carnegie Mellon University" and "Use of this dictionary for any research or commercial purpose is completely unrestricted"; it also says the group does not guarantee accuracy).
- Version used for the sample entries: CMUdict major version 0.07 (`cmudict-0.7b`, header dated 2015-07-15), as shown in the header of the copy listed below.

## What was checked (2026-12-01)
1. Licence text file `CMUDICT_LICENSE.txt` in this folder is the text of the CMUdict LICENSE as found in two independent copies that agree word for word: the `cmudict-fast` 0.8.0 crate source (`LICENSE-CMUDICT`, docs.rs) and a Hugging Face dataset copy (`cmudict.license.txt`).
2. Sample pronunciations were read from the Hugging Face copy `unity/sentis-jets-text-to-speech`, file `phoneme_dict.txt` (revision 61a1454e793a42b232f1247a1d2b608553854594), whose header reads "CMUdict -- Major Version: 0.07 ... $Date:: 2015-07-15 ... Copyright (C) 1993-2015 Carnegie Mellon University. All rights reserved."
3. The LICENSE and `cmudict.dict` files at https://github.com/cmusphinx/cmudict could NOT be opened directly from the build environment (not on the network allow-list).

## PENDING (owner / reviewer to confirm before any production use)
- P1. Open the LICENSE file in the upstream repository and confirm it is identical to `CMUDICT_LICENSE.txt`.
- P2. Download `cmudict.dict` from the upstream repository, record its commit SHA and SHA-256 in `phonetic/sources.json`, and re-check the sample lines against it.
- P3. Confirm the licence allows BJNF's commercial redistribution through the public `BJNF-dictionary-packs` repository and inside the app (the text above is BSD-style: redistribution and modification allowed if the copyright notice, conditions and disclaimer are kept).

## Obligations when CMUdict-derived data is distributed
- Keep `CMUDICT_LICENSE.txt` with the data and include the copyright notice, the two conditions and the disclaimer in the app's legal/open-source notices (binary redistribution, condition 2).
- CMUdict is General American English. Indian English pronunciations are handled by the separate BJNF override layer (`phonetic/overrides/en-in-bjnf/`), which always wins over the base layer.
