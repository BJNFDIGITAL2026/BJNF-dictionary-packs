import copy, json, os, shutil, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "tools"))
import validate_phonetic as v  # noqa: E402

COPY = ["phonetic", "schemas", "licenses/phonetic", "manifest.json"]


class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        for item in COPY:
            src, dst = os.path.join(ROOT, item), os.path.join(self.tmp, item)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copytree(src, dst) if os.path.isdir(src) else shutil.copy(src, dst)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def path(self, rel): return os.path.join(self.tmp, rel)

    def rows(self, rel): return [json.loads(l) for l in v.read_text(self.path(rel)).splitlines() if l.strip()]

    def write_rows(self, rel, rows):
        v.write_text(self.path(rel), "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows))
        self.fix_manifest()

    def fix_manifest(self):
        import hashlib
        mp = self.path("phonetic/manifest.json")
        m = v.read_json(mp)
        for g in ("datasets", "pronunciation_layers"):
            for d in m[g]:
                b = v.read_bytes(self.path(d["path"]))
                d["sha256"], d["bytes"] = hashlib.sha256(b).hexdigest(), len(b)
        v.write_text(mp, json.dumps(m, ensure_ascii=False, indent=2))

    def errors(self, production=False): return v.validate(self.tmp, production).errors

    def try_errors(self, mutate, rel=None):
        rel = rel or self.TE
        rows = self.rows(rel)
        mutate(rows)
        self.write_rows(rel, rows)
        return self.errors()

    TE = "phonetic/en-to-te/1/entries.jsonl"
    PR = "phonetic/pronunciations/en-us-cmudict/1/sample_entries.jsonl"


class SampleData(Base):
    def test_sample_data_is_valid(self):
        rep = v.validate(self.tmp)
        self.assertEqual(rep.errors, [])

    def test_sample_is_not_allowed_in_production_mode(self):
        self.assertTrue(any("not verified" in e or "production_ok" in e or "publish" in e for e in self.errors(production=True)))

    def test_all_ten_words_and_three_acronyms_are_present(self):
        keys = {(r["key"], r["acronym"]) for r in self.rows(self.TE)}
        for w in "allowed union school government agriculture education health computer phone hello".split():
            self.assertIn((w, False), keys)
        for a in ("trs", "bjnf", "tdp"):
            self.assertIn((a, True), keys)

    def test_canonical_trs_has_the_zero_width_non_joiner(self):
        trs = [r for r in self.rows(self.TE) if r["input"] == "TRS"][0]
        self.assertEqual(trs["target"], "టీఆర్‌ఎస్")

    def test_nothing_in_the_data_is_native_approved(self):
        for r in self.rows(self.TE):
            self.assertEqual(r["native_approval"], "NOT NATIVE-APPROVED")
            self.assertNotEqual(r["review_status"], "native-approved")

    def test_no_sample_target_is_a_translation(self):
        for r in self.rows(self.TE):
            self.assertNotIn(r["target"], ("పాఠశాల", "ఆరోగ్యం", "ప్రభుత్వం"))

    def test_every_entry_keeps_source_and_licence(self):
        for r in self.rows(self.TE):
            self.assertTrue(r["target_source_id"] and r["target_licence_id"])
            self.assertNotIn("source_id", r)
            self.assertNotIn("licence_id", r)
        for r in self.rows(self.PR):
            self.assertTrue(r["source_id"] and r["licence_id"] and r["source_ref"])

    def test_target_and_pronunciation_provenance_are_separate(self):
        for r in self.rows(self.TE):
            self.assertEqual((r["target_source_id"], r["target_licence_id"]), ("bjnf-owner-spec-2026-12-01", "BJNF-OWNED"))
            if r["acronym"]:
                self.assertNotIn("phonemes", r)
                self.assertNotIn("pronunciation_source_id", r)
            else:
                self.assertEqual((r["pronunciation_source_id"], r["pronunciation_licence_id"]), ("cmudict-74790861", "CMUDICT-BSD-STYLE"))

    def test_pinned_cmudict_source_record(self):
        src = {x["id"]: x for x in v.read_json(self.path("phonetic/sources.json"))["sources"]}["cmudict-74790861"]
        self.assertEqual(src["upstream_commit"], "74790861f652b15e4ac49015a90074ad62a27690")
        self.assertEqual(src["file_sha256"], "81917843c7f44ce2b094ac63873c2c7a4cf802040792c455ba3ca406891c3d22")
        self.assertEqual(src["file_bytes"], 3618488)
        self.assertEqual(src["kind"], "pronunciation")
        self.assertFalse(src["production_verified"])

    def test_licence_text_is_the_verified_upstream_text(self):
        import hashlib
        b = v.read_bytes(self.path("licenses/phonetic/CMUDICT_LICENSE.txt"))
        self.assertEqual(hashlib.sha256(b).hexdigest(), "bd4ce8e44170a5f9f481310ca85c51de3c4f851a65e679b40e603b143bd3542a")
        text = b.decode("utf-8")
        self.assertIn("Copyright (C) 1993-2015 Carnegie Mellon University. All rights reserved.", text)
        self.assertIn("1. Redistributions of source code must retain the above copyright", text)
        self.assertIn("2. Redistributions in binary form must reproduce the above copyright", text)
        self.assertIn("THIS SOFTWARE IS PROVIDED BY CARNEGIE MELLON UNIVERSITY ``AS IS'' AND", text)

    def test_government_uses_the_cmudict_variant_that_matches_the_owner_spelling(self):
        gov = [r for r in self.rows(self.TE) if r["key"] == "government"][0]
        self.assertEqual(gov["phonemes"], "G AH1 V ER0 N M AH0 N T")
        variants = {r["variant"]: r["phonemes"] for r in self.rows(self.PR) if r["key"] == "government"}
        self.assertEqual(variants[1], gov["phonemes"])
        self.assertEqual(variants[0], "G AH1 V ER0 M AH0 N T")

    def test_acronym_exact_code_points(self):
        exp = {
            "TRS": [0x0C1F, 0x0C40, 0x0C06, 0x0C30, 0x0C4D, 0x200C, 0x0C0E, 0x0C38, 0x0C4D],
            "BJNF": [0x0C2C, 0x0C40, 0x0C1C, 0x0C47, 0x0C0E, 0x0C28, 0x0C4D, 0x200C, 0x0C0E, 0x0C2B, 0x0C4D],
            "TDP": [0x0C1F, 0x0C40, 0x0C21, 0x0C40, 0x0C2A, 0x0C40],
        }
        got = {r["input"]: r["target"] for r in self.rows(self.TE) if r["acronym"]}
        for k, cps in exp.items():
            self.assertEqual([ord(c) for c in got[k]], cps, k)

    def test_acronym_owner_literals(self):
        # the strings exactly as the owner wrote them (TRS and BJNF contain U+200C)
        got = {r["input"]: r["target"] for r in self.rows(self.TE) if r["acronym"]}
        self.assertEqual(got["TRS"], "\u0c1f\u0c40\u0c06\u0c30\u0c4d\u200c\u0c0e\u0c38\u0c4d")
        self.assertEqual(got["BJNF"], "\u0c2c\u0c40\u0c1c\u0c47\u0c0e\u0c28\u0c4d\u200c\u0c0e\u0c2b\u0c4d")
        self.assertEqual(got["TDP"], "\u0c1f\u0c40\u0c21\u0c40\u0c2a\u0c40")
        self.assertEqual(got["TRS"].count("\u200c"), 1)
        self.assertEqual(got["BJNF"].count("\u200c"), 1)
        self.assertEqual(got["TDP"].count("\u200c"), 0)

    def test_override_file_exists_and_is_empty(self):
        self.assertEqual(self.rows("phonetic/overrides/en-in-bjnf/1/entries.jsonl"), [])

    def test_root_manifest_is_untouched_schema_1(self):
        m = v.read_json(self.path("manifest.json"))
        self.assertEqual(m["schema"], 1)
        self.assertFalse(any(p["code"] == "phonetic" for p in m["packs"]))


class Rejections(Base):
    def bad(self, mutate, expect, rel=None):
        rel = rel or self.TE
        rows = self.rows(rel)
        mutate(rows)
        self.write_rows(rel, rows)
        errs = self.errors()
        self.assertTrue(any(expect in e for e in errs), (expect, errs))

    def test_missing_field(self): self.bad(lambda r: r[0].pop("target_licence_id"), "missing field target_licence_id")
    def test_unknown_field(self): self.bad(lambda r: r[0].update(extra=1), "unknown field")
    def test_bad_language(self): self.bad(lambda r: r[0].update(lang="xx"), "lang is not one of")
    def test_key_must_be_lowercase_input(self): self.bad(lambda r: r[0].update(key="Allowed"), "key must be lower-case")
    def test_key_must_match_input(self): self.bad(lambda r: r[0].update(key="other"), "lower-cased input")
    def test_latin_letters_in_telugu_target(self): self.bad(lambda r: r[0].update(target="alowd"), "outside the te script")
    def test_other_script_in_telugu_target(self): self.bad(lambda r: r[0].update(target="अल"), "outside the te script")
    def test_translation_is_refused(self): self.bad(lambda r: r[3].update(target="పాఠశాల"), "meaning translation")
    def test_duplicate_entry(self): self.bad(lambda r: r.append(copy.deepcopy(r[0])), "duplicate entry")
    def test_unknown_source_is_quarantined(self): self.bad(lambda r: r[0].update(target_source_id="mystery"), "unknown target_source_id")
    def test_unknown_licence_is_quarantined(self): self.bad(lambda r: r[0].update(target_licence_id="MYSTERY"), "unknown target_licence_id")
    def test_licence_must_match_source(self): self.bad(lambda r: r[0].update(target_licence_id="CMUDICT-BSD-STYLE"), "does not match the licence of source")
    def test_acronym_needs_capitals(self): self.bad(lambda r: r[11].update(input="Trs", key="trs"), "2-8 capital")
    def test_acronym_case_handling(self): self.bad(lambda r: r[11].update(case_handling="fold"), "acronym-upper-only")
    def test_bad_phonemes(self): self.bad(lambda r: r[0].update(phonemes="not phonemes!"), "phonemes must be")
    def test_non_nfc_target(self): self.bad(lambda r: r[0].update(target="\u0c15\u0c46\u0c56"), "not NFC-normalized")

    def test_native_approval_needs_reviewer_and_date(self):
        self.bad(lambda r: r[0].update(native_approval="NATIVE-APPROVED", review_status="native-approved"), "reviewed_by and reviewed_at")

    def test_auto_generated_can_never_be_native_approved(self):
        self.bad(lambda r: r[0].update(native_approval="NATIVE-APPROVED", review_status="auto-generated", reviewed_by="x", reviewed_at="2026-12-01"), "can never be native-approved")

    def test_native_approved_status_needs_flag(self): self.bad(lambda r: r[0].update(review_status="native-approved"), "requires native_approval")

    # ---- provenance separation (Stage 1 correction C) ----
    def test_old_single_source_fields_are_rejected(self):
        def m(r): r[0].update(source_id="bjnf-owner-spec-2026-12-01", licence_id="BJNF-OWNED")
        self.bad(m, "unknown field source_id")

    def test_both_provenances_attributed_to_the_owner_is_rejected(self):
        def m(r): r[0].update(pronunciation_source_id="bjnf-owner-spec-2026-12-01", pronunciation_licence_id="BJNF-OWNED")
        errs = self.try_errors(m)
        self.assertTrue(any("must come from a 'pronunciation' source" in e for e in errs), errs)

    def test_target_attributed_to_cmudict_is_rejected(self):
        def m(r): r[0].update(target_source_id="cmudict-74790861", target_licence_id="CMUDICT-BSD-STYLE")
        errs = self.try_errors(m)
        self.assertTrue(any("must come from a 'target-spelling' source" in e for e in errs), errs)

    def test_phonemes_need_pronunciation_provenance(self):
        def m(r): r[0].pop("pronunciation_source_id"); r[0].pop("pronunciation_licence_id")
        self.bad(m, "phonemes need pronunciation_source_id and pronunciation_licence_id")

    def test_pronunciation_provenance_without_phonemes_is_rejected(self):
        def m(r): r[11].update(pronunciation_source_id="cmudict-74790861", pronunciation_licence_id="CMUDICT-BSD-STYLE")
        self.bad(m, "pronunciation provenance given without phonemes")

    def test_phonemes_must_exist_in_a_pronunciation_layer(self):
        self.bad(lambda r: r[0].update(phonemes="AH0 L AW1 T"), "not found in any pronunciation layer")

    def test_pronunciation_source_must_be_the_layers_source(self):
        lp = self.path("phonetic/sources.json")
        d = v.read_json(lp)
        d["sources"].append({"id": "other-pron", "kind": "pronunciation", "licence_id": "CMUDICT-BSD-STYLE", "verified_upstream": False})
        v.write_text(lp, json.dumps(d))
        def m(r): r[0].update(pronunciation_source_id="other-pron")
        errs = self.try_errors(m)
        self.assertTrue(any("is not the source of those phonemes" in e for e in errs), errs)

    def test_acronym_cannot_have_phonemes(self):
        def m(r): r[11].update(phonemes="T IY1", pronunciation_source_id="cmudict-74790861", pronunciation_licence_id="CMUDICT-BSD-STYLE")
        errs = self.try_errors(m)
        self.assertTrue(any("acronym is spelled by letter names" in e for e in errs), errs)

    def test_source_kind_is_required_and_checked(self):
        lp = self.path("phonetic/sources.json")
        d = v.read_json(lp)
        d["sources"][1]["kind"] = "whatever"
        v.write_text(lp, json.dumps(d))
        self.assertTrue(any("kind must be one of" in e for e in self.errors()))

    def test_verified_pronunciation_source_needs_pinned_commit_and_hash(self):
        lp = self.path("phonetic/sources.json")
        d = v.read_json(lp)
        d["sources"][0]["upstream_commit"] = "PENDING"
        v.write_text(lp, json.dumps(d))
        self.assertTrue(any("pinned upstream_commit" in e for e in self.errors()))

    def test_production_needs_production_verified_source(self):
        self.assertTrue(any("not production-verified" in e for e in self.errors(production=True)))

    # ---- Telugu acronym U+200C placement ----
    def test_stray_zwnj_in_acronym_is_rejected(self):
        self.bad(lambda r: r[11].update(target="\u200c" + r[11]["target"]), "U+200C must stand between a virama and the next Telugu letter")

    def test_zwnj_after_a_vowel_sign_is_rejected(self):
        self.bad(lambda r: r[13].update(target="\u0c1f\u0c40\u200c\u0c21\u0c40\u0c2a\u0c40"), "U+200C must stand between a virama")

    def test_pronunciation_bad_phonemes(self): self.bad(lambda r: r[0].update(phonemes="aa bb"), "phonemes must be", self.PR)
    def test_pronunciation_duplicate(self): self.bad(lambda r: r.append(copy.deepcopy(r[0])), "duplicate key and variant", self.PR)
    def test_pronunciation_never_native_approved(self): self.bad(lambda r: r[0].update(review_status="native-approved"), "never native-approved", self.PR)

    def test_override_needs_reason_and_dialect(self):
        rel = "phonetic/overrides/en-in-bjnf/1/entries.jsonl"
        row = {"key": "schedule", "variant": 0, "phonemes": "SH EH1 D Y UW0 L", "layer": "override", "source_id": "cmudict-0.7b", "licence_id": "CMUDICT-BSD-STYLE", "review_status": "auto-generated"}
        self.write_rows(rel, [row])
        errs = self.errors()
        self.assertTrue(any("needs a reason" in e for e in errs))
        self.assertTrue(any("dialect en-IN" in e for e in errs))
        row.update(reason="Indian English says SH", dialect="en-IN")
        self.write_rows(rel, [row])
        self.assertFalse(any("override" in e and ("reason" in e or "dialect" in e) for e in self.errors()))

    def test_non_commercial_licence_is_refused(self):
        lp = self.path("phonetic/licences.json")
        d = v.read_json(lp)
        d["licences"].append({"id": "CC-BY-NC-4.0", "name": "x", "commercial_use_ok": False, "attribution_required": False, "text_file": "", "production_ok": False})
        v.write_text(lp, json.dumps(d))
        errs = self.errors()
        self.assertTrue(any("non-commercial" in e for e in errs))

    def test_manifest_hash_mismatch(self):
        v.append_text(self.path(self.TE), "\n")
        self.assertTrue(any("sha256 does not match" in e for e in self.errors()))

    def test_manifest_path_must_stay_in_phonetic(self):
        mp = self.path("phonetic/manifest.json")
        m = v.read_json(mp)
        m["datasets"][0]["path"] = "packs/te/1/te.txt.gz"
        v.write_text(mp, json.dumps(m))
        self.assertTrue(any("inside phonetic/" in e for e in self.errors()))

    def test_licence_text_file_must_exist(self):
        os.remove(self.path("licenses/phonetic/CMUDICT_LICENSE.txt"))
        self.assertTrue(any("text_file" in e and "missing" in e for e in self.errors()))

    def test_invalid_json_line(self):
        v.append_text(self.path(self.TE), "{not json}\n")
        self.fix_manifest()
        self.assertTrue(any("not valid JSON" in e for e in self.errors()))


class SchemaConsistency(unittest.TestCase):
    def test_schema_files_match_the_validator(self):
        for name, req, allowed in (("phonetic-entry", v.ENTRY_REQUIRED, v.ENTRY_ALLOWED), ("pronunciation-entry", v.PRON_REQUIRED, v.PRON_ALLOWED)):
            s = v.read_json(os.path.join(ROOT, "schemas", name + ".schema.json"))
            self.assertEqual(sorted(s["required"]), sorted(req))
            self.assertEqual(set(s["properties"]), set(allowed))
            self.assertFalse(s["additionalProperties"])

    def test_language_list_is_the_22_scheduled_languages(self):
        self.assertEqual(len(v.LANGS), 22)
        self.assertEqual(set(v.LANGS), set(v.SCRIPT))
        s = v.read_json(os.path.join(ROOT, "schemas", "phonetic-entry.schema.json"))
        self.assertEqual(s["properties"]["lang"]["enum"], v.LANGS)

    def test_script_check(self):
        self.assertTrue(v.script_ok("అలౌడ్", "te")[0])
        self.assertFalse(v.script_ok("abc", "te")[0])
        self.assertTrue(v.script_ok("अल", "hi")[0])
        self.assertTrue(v.script_ok("ال", "ur")[0])
        self.assertTrue(v.script_ok("ᱚᱛ", "sat")[0])

    def test_jsonschema_agrees_when_installed(self):
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema is not installed")
        s = v.read_json(os.path.join(ROOT, "schemas", "phonetic-entry.schema.json"))
        jsonschema.Draft202012Validator.check_schema(s)
        for line in v.read_text(os.path.join(ROOT, "phonetic/en-to-te/1/entries.jsonl")).splitlines():
            jsonschema.validate(json.loads(line), s)
        sp = v.read_json(os.path.join(ROOT, "schemas", "pronunciation-entry.schema.json"))
        jsonschema.Draft202012Validator.check_schema(sp)
        for line in v.read_text(os.path.join(ROOT, "phonetic/pronunciations/en-us-cmudict/1/sample_entries.jsonl")).splitlines():
            jsonschema.validate(json.loads(line), sp)


class VerifyTool(unittest.TestCase):
    def test_parse_cmudict_reads_variants_and_comments(self):
        import verify_cmudict_samples as vc
        idx = vc.parse_cmudict("hello HH AH0 L OW1\nhello(2) HH EH0 L OW1\nx Y Z # a comment\n")
        self.assertEqual(idx[("hello", 0)][0], "HH AH0 L OW1")
        self.assertEqual(idx[("hello", 1)][0], "HH EH0 L OW1")
        self.assertEqual(idx[("x", 0)][0], "Y Z")
        self.assertEqual(idx[("hello", 1)][1], 2)

    def test_wrong_file_is_refused(self):
        import verify_cmudict_samples as vc
        d = tempfile.mkdtemp()
        try:
            f = os.path.join(d, "cmudict.dict")
            with open(f, "w") as fh: fh.write("allowed AH0 L AW1 D\n")
            checked, problems = vc.verify(ROOT, f)
            self.assertTrue(problems and "not the pinned file" in problems[0])
        finally:
            shutil.rmtree(d, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
