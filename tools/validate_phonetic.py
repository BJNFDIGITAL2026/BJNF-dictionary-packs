#!/usr/bin/env python3
"""Validates the BJNF phonetic transliteration data layer (phonetic/, schemas/, licenses/phonetic/).

Standard library only. Usage:
    python3 tools/validate_phonetic.py [--root .] [--report report.json] [--production]

Exit code 0 = no errors. Errors never become warnings silently; a sample/unverified source is a warning unless --production is given,
in which case it is an error (production data may only come from verified sources and verified licences).
The root manifest.json (word packs, schema 1) and packs/ are never read or written by this tool.
"""
import argparse, hashlib, json, os, re, sys, unicodedata

LANGS = ["as", "bn", "brx", "doi", "gu", "hi", "kn", "ks", "kok", "mai", "ml", "mni", "mr", "ne", "or", "pa", "sa", "sat", "sd", "ta", "te", "ur"]
DEV = [(0x0900, 0x097F)]
ARAB = [(0x0600, 0x06FF), (0x0750, 0x077F), (0xFB50, 0xFDFF), (0xFE70, 0xFEFF)]
BENG = [(0x0980, 0x09FF)]
# Allowed Unicode ranges of the target script per language. Joiners (ZWNJ U+200C, ZWJ U+200D) are allowed everywhere.
SCRIPT = {
    "as": BENG, "bn": BENG, "brx": DEV, "doi": DEV, "gu": [(0x0A80, 0x0AFF)], "hi": DEV, "kn": [(0x0C80, 0x0CFF)], "ks": ARAB + DEV, "kok": DEV,
    "mai": DEV, "ml": [(0x0D00, 0x0D7F)], "mni": [(0xAAE0, 0xAAFF), (0xABC0, 0xABFF)] + BENG, "mr": DEV, "ne": DEV, "or": [(0x0B00, 0x0B7F)],
    "pa": [(0x0A00, 0x0A7F)], "sa": DEV, "sat": [(0x1C50, 0x1C7F)], "sd": ARAB + DEV, "ta": [(0x0B80, 0x0BFF)], "te": [(0x0C00, 0x0C7F)], "ur": ARAB,
}
JOINERS = {0x200C, 0x200D}
REVIEW = ["auto-generated", "owner-supplied", "reviewed", "native-approved"]
NATIVE = ["NOT NATIVE-APPROVED", "NATIVE-APPROVED"]
KEY_RE = re.compile(r"^[a-z0-9][a-z0-9'\-]{0,63}$")
SRC_RE = re.compile(r"^[a-z0-9][a-z0-9._\-]{1,63}$")
LIC_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9._\-]{1,63}$")
PH_RE = re.compile(r"^[A-Z]{1,3}[0-2]?( [A-Z]{1,3}[0-2]?)*$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
# Provenance is recorded separately: the target spelling (who wrote the Telugu etc.) and the pronunciation (where the phonemes came from).
ENTRY_REQUIRED = ["input", "key", "lang", "target", "alternates", "acronym", "case_handling", "target_source_id", "target_licence_id", "review_status", "native_approval"]
ENTRY_ALLOWED = set(ENTRY_REQUIRED) | {"phonemes", "pronunciation_source_id", "pronunciation_licence_id", "reviewed_by", "reviewed_at", "notes"}
PRON_REQUIRED = ["key", "variant", "phonemes", "layer", "source_id", "licence_id", "review_status"]
PRON_ALLOWED = set(PRON_REQUIRED) | {"dialect", "source_line", "source_ref", "reason"}
SOURCE_KINDS = ("pronunciation", "target-spelling")
# Licence ids that can never be used (the BJNF Legal Safe Data Policy forbids non-commercial data).
FORBIDDEN_LICENCE = re.compile(r"(^|[-_.])NC([-_.]|$)|NONCOMMERCIAL|NON-COMMERCIAL", re.I)


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def read_text(path):
    return read_bytes(path).decode("utf-8")


def read_json(path):
    return json.loads(read_text(path))


def write_text(path, text):
    with open(path, "w", encoding="utf-8") as f:
        f.write(text)


def append_text(path, text):
    with open(path, "a", encoding="utf-8") as f:
        f.write(text)


class Report:
    def __init__(self):
        self.errors, self.warnings, self.stats = [], [], {}
        self._warn = {}

    def err(self, where, msg): self.errors.append(f"{where}: {msg}")
    def warn(self, where, msg):
        # one line per file and message, with the number of entries it applies to (keeps the report readable)
        path = where.split(":")[0] if re.search(r":\d+$", where) else where
        self._warn[(path, msg)] = self._warn.get((path, msg), 0) + 1
        self.warnings = [f"{p}: {m} ({n} entries)" if n > 1 else f"{p}: {m}" for (p, m), n in self._warn.items()]


def script_ok(text, lang):
    ranges = SCRIPT[lang]
    for ch in text:
        cp = ord(ch)
        if cp in JOINERS or ch == " ":
            continue
        if not any(a <= cp <= b for a, b in ranges):
            return False, ch
    return True, ""


def load_jsonl(path, rep):
    rows = []
    if not os.path.exists(path):
        rep.err(path, "file is missing")
        return rows
    raw = read_bytes(path)
    try:
        text = raw.decode("utf-8")
    except UnicodeDecodeError:
        rep.err(path, "not valid UTF-8")
        return rows
    for n, line in enumerate(text.splitlines(), 1):
        if not line.strip():
            continue
        try:
            obj = json.loads(line)
        except ValueError as e:
            rep.err(f"{path}:{n}", f"not valid JSON ({e})")
            continue
        if not isinstance(obj, dict):
            rep.err(f"{path}:{n}", "line is not a JSON object")
            continue
        rows.append((n, obj))
    return rows


def check_registry(root, rep):
    lic, src = {}, {}
    try:
        lj = read_json(os.path.join(root, "phonetic/licences.json"))
        for l in lj.get("licences", []):
            lic[l.get("id")] = l
    except Exception as e:
        rep.err("phonetic/licences.json", f"cannot read ({e})")
    try:
        sj = read_json(os.path.join(root, "phonetic/sources.json"))
        for s in sj.get("sources", []):
            src[s.get("id")] = s
    except Exception as e:
        rep.err("phonetic/sources.json", f"cannot read ({e})")
    for lid, l in lic.items():
        where = f"licences.json[{lid}]"
        if not isinstance(lid, str) or not LIC_RE.match(lid): rep.err(where, "bad licence id")
        if isinstance(lid, str) and FORBIDDEN_LICENCE.search(lid): rep.err(where, "non-commercial licences are forbidden")
        if l.get("commercial_use_ok") is not True: rep.err(where, "commercial_use_ok must be true (Legal Safe Data Policy)")
        tf = l.get("text_file")
        if tf and not os.path.exists(os.path.join(root, tf)): rep.err(where, f"text_file {tf} is missing")
        if l.get("attribution_required") and not tf: rep.err(where, "attribution_required but no text_file to keep with the data")
    for sid, s in src.items():
        where = f"sources.json[{sid}]"
        if not isinstance(sid, str) or not SRC_RE.match(sid): rep.err(where, "bad source id")
        if s.get("licence_id") not in lic: rep.err(where, f"unknown licence_id {s.get('licence_id')!r} (quarantine)")
        if s.get("kind") not in SOURCE_KINDS: rep.err(where, f"kind must be one of {SOURCE_KINDS}")
        if s.get("kind") == "pronunciation" and s.get("verified_upstream"):
            for k in ("upstream_commit", "file_sha256"):
                if not re.fullmatch(r"[0-9a-f]{40}" if k == "upstream_commit" else r"[0-9a-f]{64}", str(s.get(k, ""))): rep.err(where, f"a verified pronunciation source needs a pinned {k}")
            if not isinstance(s.get("file_bytes"), int) or s["file_bytes"] <= 0: rep.err(where, "a verified pronunciation source needs file_bytes")
    return lic, src


def check_provenance(where, label, sid, lid, kind, lic, src, rep, production):
    """One provenance pair (source id + licence id) of the given kind. label is target or pronunciation."""
    if not isinstance(sid, str) or not SRC_RE.match(sid):
        rep.err(where, f"bad {label}_source_id"); return
    if sid not in src:
        rep.err(where, f"unknown {label}_source_id {sid!r} (quarantine: unknown provenance)"); return
    if not isinstance(lid, str) or not LIC_RE.match(lid):
        rep.err(where, f"bad {label}_licence_id"); return
    if lid not in lic:
        rep.err(where, f"unknown {label}_licence_id {lid!r} (quarantine: unknown licence)"); return
    if FORBIDDEN_LICENCE.search(lid): rep.err(where, "non-commercial licence is forbidden")
    if src[sid].get("kind") != kind:
        rep.err(where, f"{label} provenance points to source {sid!r} of kind {src[sid].get('kind')!r}; a {label} must come from a {kind!r} source")
    if src[sid].get("licence_id") != lid:
        rep.err(where, f"{label}_licence_id {lid!r} does not match the licence of source {sid!r}")
    if not src[sid].get("verified_upstream"):
        (rep.err if production else rep.warn)(where, f"source {sid!r} is not verified against upstream (sample data only)")
    if production and not src[sid].get("production_verified"): rep.err(where, f"source {sid!r} is not production-verified")
    if not lic[lid].get("production_ok"):
        (rep.err if production else rep.warn)(where, f"licence {lid!r} is not marked production_ok")


def check_review(where, e, rep):
    rs, na = e.get("review_status"), e.get("native_approval")
    if rs not in REVIEW: rep.err(where, f"review_status must be one of {REVIEW}")
    if na is not None and na not in NATIVE: rep.err(where, f"native_approval must be one of {NATIVE}")
    if na == "NATIVE-APPROVED":
        if rs != "native-approved": rep.err(where, "NATIVE-APPROVED requires review_status native-approved")
        if not e.get("reviewed_by") or not DATE_RE.match(str(e.get("reviewed_at", ""))):
            rep.err(where, "NATIVE-APPROVED requires reviewed_by and reviewed_at (YYYY-MM-DD)")
    if rs == "native-approved" and na != "NATIVE-APPROVED": rep.err(where, "review_status native-approved requires native_approval NATIVE-APPROVED")
    if rs == "auto-generated" and (na == "NATIVE-APPROVED"): rep.err(where, "auto-generated entries can never be native-approved automatically")


def load_blocklist(root):
    bl = set()
    p = os.path.join(root, "phonetic/blocklist/known_translations.tsv")
    if os.path.exists(p):
        for line in read_text(p).splitlines():
            if line.startswith("#") or not line.strip(): continue
            parts = line.rstrip("\n").split("\t")
            if len(parts) >= 3: bl.add((parts[0].lower(), parts[1], unicodedata.normalize("NFC", parts[2])))
    return bl


def check_entries(root, path, lic, src, rep, production, blocklist, pron_index):
    rows = load_jsonl(os.path.join(root, path), rep)
    seen = set()
    for n, e in rows:
        where = f"{path}:{n}"
        for k in ENTRY_REQUIRED:
            if k not in e: rep.err(where, f"missing field {k}")
        for k in e:
            if k not in ENTRY_ALLOWED: rep.err(where, f"unknown field {k}")
        inp, key, lang, target = e.get("input"), e.get("key"), e.get("lang"), e.get("target")
        if not isinstance(inp, str) or not inp or len(inp) > 64: rep.err(where, "input must be 1-64 characters")
        if not isinstance(key, str) or not KEY_RE.match(key): rep.err(where, "key must be lower-case ASCII (a-z 0-9 ' -)")
        elif isinstance(inp, str) and inp.lower() != key: rep.err(where, "key must be the lower-cased input")
        if lang not in LANGS: rep.err(where, "lang is not one of the 22 scheduled-language codes")
        if not isinstance(e.get("acronym"), bool): rep.err(where, "acronym must be true or false")
        if e.get("case_handling") not in ("fold", "acronym-upper-only"): rep.err(where, "case_handling must be fold or acronym-upper-only")
        if e.get("acronym") is True:
            if e.get("case_handling") != "acronym-upper-only": rep.err(where, "an acronym must use case_handling acronym-upper-only")
            if isinstance(inp, str) and not (inp.isalpha() and inp.isupper() and inp.isascii() and 2 <= len(inp) <= 8): rep.err(where, "an acronym input must be 2-8 capital ASCII letters")
        elif isinstance(inp, str) and e.get("case_handling") == "acronym-upper-only": rep.err(where, "acronym-upper-only is only for acronyms")
        alts = e.get("alternates")
        if not isinstance(alts, list) or any(not isinstance(a, str) or not a or len(a) > 128 for a in alts) or len(set(alts)) != len(alts): rep.err(where, "alternates must be a list of unique non-empty strings")
        if "phonemes" in e and (not isinstance(e["phonemes"], str) or not PH_RE.match(e["phonemes"])): rep.err(where, "phonemes must be ARPAbet symbols separated by spaces")
        if isinstance(target, str) and lang in SCRIPT:
            if not target or len(target) > 128: rep.err(where, "target must be 1-128 characters")
            if unicodedata.normalize("NFC", target) != target: rep.err(where, "target is not NFC-normalized")
            ok, bad = script_ok(target, lang)
            if not ok: rep.err(where, f"target contains {bad!r} (U+{ord(bad):04X}) outside the {lang} script")
            for a in (alts if isinstance(alts, list) else []):
                if isinstance(a, str):
                    ok, bad = script_ok(a, lang)
                    if not ok: rep.err(where, f"alternate contains {bad!r} outside the {lang} script")
            if isinstance(key, str) and (key, lang, unicodedata.normalize("NFC", target)) in blocklist:
                rep.err(where, "target is a meaning translation, not a phonetic spelling (blocklist)")
        elif not isinstance(target, str): rep.err(where, "target must be a string")
        dup = (key, lang, e.get("acronym"), target)
        if dup in seen: rep.err(where, "duplicate entry (same key, language, target)")
        seen.add(dup)
        check_provenance(where, "target", e.get("target_source_id"), e.get("target_licence_id"), "target-spelling", lic, src, rep, production)
        has_ph = "phonemes" in e
        has_pp = "pronunciation_source_id" in e or "pronunciation_licence_id" in e
        if has_ph:
            if "pronunciation_source_id" not in e or "pronunciation_licence_id" not in e:
                rep.err(where, "phonemes need pronunciation_source_id and pronunciation_licence_id (provenance of the pronunciation)")
            else:
                check_provenance(where, "pronunciation", e.get("pronunciation_source_id"), e.get("pronunciation_licence_id"), "pronunciation", lic, src, rep, production)
                hit = pron_index.get((key, e.get("phonemes")))
                if hit is None: rep.err(where, "phonemes are not found in any pronunciation layer for this key")
                elif e.get("pronunciation_source_id") not in hit: rep.err(where, f"pronunciation_source_id {e.get('pronunciation_source_id')!r} is not the source of those phonemes (layers say {sorted(hit)})")
        elif has_pp:
            rep.err(where, "pronunciation provenance given without phonemes")
        if e.get("acronym") is True and has_ph: rep.err(where, "an acronym is spelled by letter names; it has no pronunciation phonemes")
        if e.get("acronym") is True and lang == "te" and isinstance(target, str): check_telugu_acronym_zwnj(where, target, rep)
        check_review(where, e, rep)
    rep.stats[path] = len(rows)
    return rows


def check_telugu_acronym_zwnj(where, target, rep):
    """U+200C may only stand between a virama (U+0C4D) and the next Telugu letter (never first, last, doubled or after another sign)."""
    for i, ch in enumerate(target):
        if ch != "\u200c": continue
        prev = target[i - 1] if i > 0 else ""
        nxt = target[i + 1] if i + 1 < len(target) else ""
        if prev != "\u0c4d" or not nxt or not ("\u0c05" <= nxt <= "\u0c39"):
            rep.err(where, "U+200C must stand between a virama and the next Telugu letter")


def check_pron(root, path, lic, src, rep, production, expect_layer):
    rows = load_jsonl(os.path.join(root, path), rep)
    seen = set()
    for n, e in rows:
        where = f"{path}:{n}"
        for k in PRON_REQUIRED:
            if k not in e: rep.err(where, f"missing field {k}")
        for k in e:
            if k not in PRON_ALLOWED: rep.err(where, f"unknown field {k}")
        if not isinstance(e.get("key"), str) or not KEY_RE.match(e.get("key", "")): rep.err(where, "key must be lower-case ASCII")
        if not isinstance(e.get("variant"), int) or isinstance(e.get("variant"), bool) or e["variant"] < 0: rep.err(where, "variant must be an integer >= 0")
        if not isinstance(e.get("phonemes"), str) or not PH_RE.match(e.get("phonemes", "")): rep.err(where, "phonemes must be ARPAbet symbols separated by spaces")
        if e.get("layer") not in ("base", "override"): rep.err(where, "layer must be base or override")
        elif e["layer"] != expect_layer: rep.err(where, f"layer must be {expect_layer} in this file")
        if e.get("layer") == "override":
            if not e.get("reason"): rep.err(where, "an override needs a reason")
            if e.get("dialect") != "en-IN": rep.err(where, "an override must have dialect en-IN")
        if (e.get("key"), e.get("variant")) in seen: rep.err(where, "duplicate key and variant")
        seen.add((e.get("key"), e.get("variant")))
        check_provenance(where, "pronunciation", e.get("source_id"), e.get("licence_id"), "pronunciation", lic, src, rep, production)
        rs = e.get("review_status")
        if rs not in REVIEW: rep.err(where, f"review_status must be one of {REVIEW}")
        if rs == "native-approved": rep.err(where, "pronunciation entries are never native-approved here (only target spellings are)")
    rep.stats[path] = len(rows)
    return rows


def check_manifest(root, rep, production):
    mp = os.path.join(root, "phonetic/manifest.json")
    try: m = read_json(mp)
    except Exception as e:
        rep.err("phonetic/manifest.json", f"cannot read ({e})")
        return None
    if m.get("schema") != 1 or m.get("kind") != "phonetic": rep.err("phonetic/manifest.json", 'must have schema 1 and kind "phonetic"')
    for group in ("datasets", "pronunciation_layers"):
        for d in m.get(group, []):
            where = f"phonetic/manifest.json[{d.get('id')}]"
            path = d.get("path", "")
            full = os.path.join(root, path)
            if not path.startswith("phonetic/") or ".." in path: rep.err(where, "path must stay inside phonetic/")
            if not os.path.exists(full): rep.err(where, "file is missing"); continue
            b = read_bytes(full)
            if hashlib.sha256(b).hexdigest() != d.get("sha256"): rep.err(where, "sha256 does not match the file (published versions are immutable: raise the version instead)")
            if len(b) != d.get("bytes"): rep.err(where, "bytes does not match the file")
            if production and d.get("publish") is not True: rep.err(where, "not marked publish:true")
    return m


def validate(root, production=False):
    rep = Report()
    for f in ("schemas/phonetic-entry.schema.json", "schemas/pronunciation-entry.schema.json"):
        try:
            s = read_json(os.path.join(root, f))
            if sorted(s.get("required", [])) != sorted(ENTRY_REQUIRED if "phonetic-entry" in f else PRON_REQUIRED): rep.err(f, "required fields differ from the validator")
            if set(s.get("properties", {})) != (ENTRY_ALLOWED if "phonetic-entry" in f else PRON_ALLOWED): rep.err(f, "properties differ from the validator")
        except Exception as e:
            rep.err(f, f"cannot read ({e})")
    lic, src = check_registry(root, rep)
    blocklist = load_blocklist(root)
    m = check_manifest(root, rep, production)
    if m:
        pron_index = {}
        for d in m.get("pronunciation_layers", []):
            for _, r in check_pron(root, d["path"], lic, src, rep, production, d.get("layer")):
                pron_index.setdefault((r.get("key"), r.get("phonemes")), set()).add(r.get("source_id"))
        for d in m.get("datasets", []): check_entries(root, d["path"], lic, src, rep, production, blocklist, pron_index)
    # the root word-pack contract must be untouched by this layer
    try:
        root_m = read_json(os.path.join(root, "manifest.json"))
        if root_m.get("schema") != 1 or any(p.get("code") in ("phonetic",) for p in root_m.get("packs", [])): rep.err("manifest.json", "root manifest must stay schema 1 word packs")
    except Exception as e:
        rep.err("manifest.json", f"cannot read ({e})")
    return rep


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
    ap.add_argument("--report", default="")
    ap.add_argument("--production", action="store_true")
    a = ap.parse_args(argv)
    rep = validate(os.path.abspath(a.root), a.production)
    out = {"ok": not rep.errors, "errors": rep.errors, "warnings": rep.warnings, "entries_checked": rep.stats, "mode": "production" if a.production else "sample"}
    if a.report: write_text(a.report, json.dumps(out, ensure_ascii=False, indent=2) + "\n")
    print(json.dumps(out, ensure_ascii=False, indent=2))
    return 0 if not rep.errors else 1


if __name__ == "__main__":
    sys.exit(main())
