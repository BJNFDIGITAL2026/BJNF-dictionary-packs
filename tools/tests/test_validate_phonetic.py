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
        for rel in (self.TE, self.PR):
            for r in self.rows(rel):
                self.assertTrue(r["source_id"] and r["licence_id"])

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

    def test_missing_field(self): self.bad(lambda r: r[0].pop("licence_id"), "missing field licence_id")
    def test_unknown_field(self): self.bad(lambda r: r[0].update(extra=1), "unknown field")
    def test_bad_language(self): self.bad(lambda r: r[0].update(lang="xx"), "lang is not one of")
    def test_key_must_be_lowercase_input(self): self.bad(lambda r: r[0].update(key="Allowed"), "key must be lower-case")
    def test_key_must_match_input(self): self.bad(lambda r: r[0].update(key="other"), "lower-cased input")
    def test_latin_letters_in_telugu_target(self): self.bad(lambda r: r[0].update(target="alowd"), "outside the te script")
    def test_other_script_in_telugu_target(self): self.bad(lambda r: r[0].update(target="अल"), "outside the te script")
    def test_translation_is_refused(self): self.bad(lambda r: r[2].update(target="పాఠశాల"), "meaning translation")
    def test_duplicate_entry(self): self.bad(lambda r: r.append(copy.deepcopy(r[0])), "duplicate entry")
    def test_unknown_source_is_quarantined(self): self.bad(lambda r: r[0].update(source_id="mystery"), "unknown source_id")
    def test_unknown_licence_is_quarantined(self): self.bad(lambda r: r[0].update(licence_id="MYSTERY"), "unknown licence_id")
    def test_licence_must_match_source(self): self.bad(lambda r: r[0].update(licence_id="CMUDICT-BSD-STYLE"), "does not match the licence of source")
    def test_acronym_needs_capitals(self): self.bad(lambda r: r[10].update(input="Trs", key="trs"), "2-8 capital")
    def test_acronym_case_handling(self): self.bad(lambda r: r[10].update(case_handling="fold"), "acronym-upper-only")
    def test_bad_phonemes(self): self.bad(lambda r: r[0].update(phonemes="not phonemes!"), "phonemes must be")
    def test_non_nfc_target(self): self.bad(lambda r: r[0].update(target="\u0c15\u0c46\u0c56"), "not NFC-normalized")

    def test_native_approval_needs_reviewer_and_date(self):
        self.bad(lambda r: r[0].update(native_approval="NATIVE-APPROVED", review_status="native-approved"), "reviewed_by and reviewed_at")

    def test_auto_generated_can_never_be_native_approved(self):
        self.bad(lambda r: r[0].update(native_approval="NATIVE-APPROVED", review_status="auto-generated", reviewed_by="x", reviewed_at="2026-12-01"), "can never be native-approved")

    def test_native_approved_status_needs_flag(self): self.bad(lambda r: r[0].update(review_status="native-approved"), "requires native_approval")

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


if __name__ == "__main__":
    unittest.main()
