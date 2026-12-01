#!/usr/bin/env python3
"""Checks the pronunciation sample entries against the pinned upstream cmudict.dict.

    git clone --depth 1 https://github.com/cmusphinx/cmudict.git /some/empty/dir
    git -C /some/empty/dir checkout <upstream_commit from phonetic/sources.json>
    python3 tools/verify_cmudict_samples.py --cmudict /some/empty/dir/cmudict.dict

Fails when the file is not byte-identical to the pinned one (sha256 and size from phonetic/sources.json) or when any entry differs from its line.
"""
import argparse, hashlib, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import validate_phonetic as v  # noqa: E402  (file helpers)


def parse_cmudict(text):
    """Returns {(word, variant_index): (phonemes, line_number, line)}. 'word(2)' is variant index 1."""
    out = {}
    for n, line in enumerate(text.splitlines(), 1):
        m = re.match(r"^(\S+?)(?:\((\d+)\))? (.*)$", line)
        if not m: continue
        out[(m.group(1), int(m.group(2) or 1) - 1)] = (m.group(3).split(" #")[0].strip().upper(), n, line)
    return out


def verify(root, cmudict_path):
    problems = []
    raw = v.read_bytes(cmudict_path)
    src = {s["id"]: s for s in v.read_json(os.path.join(root, "phonetic/sources.json"))["sources"]}
    idx = parse_cmudict(raw.decode("utf-8"))
    manifest = v.read_json(os.path.join(root, "phonetic/manifest.json"))
    checked = 0
    for layer in manifest["pronunciation_layers"]:
        if layer["layer"] != "base": continue
        rows = [json.loads(l) for l in v.read_text(os.path.join(root, layer["path"])).splitlines() if l.strip()]
        for r in rows:
            s = src[r["source_id"]]
            if hashlib.sha256(raw).hexdigest() != s["file_sha256"] or len(raw) != s["file_bytes"]:
                problems.append(f"{r['key']}: cmudict.dict is not the pinned file (sha256/size differ)"); break
            hit = idx.get((r["key"], r["variant"]))
            if hit is None: problems.append(f"{r['key']}({r['variant']}): not in cmudict.dict")
            elif hit[0] != r["phonemes"]: problems.append(f"{r['key']}({r['variant']}): phonemes differ ({hit[0]!r} upstream)")
            elif r.get("source_ref") != f"cmudict.dict:{hit[1]}": problems.append(f"{r['key']}({r['variant']}): source_ref should be cmudict.dict:{hit[1]}")
            elif r.get("source_line") != hit[2]: problems.append(f"{r['key']}({r['variant']}): source_line differs from the file")
            checked += 1
    return checked, problems


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--cmudict", required=True)
    ap.add_argument("--root", default=os.path.join(HERE, ".."))
    a = ap.parse_args(argv)
    checked, problems = verify(os.path.abspath(a.root), a.cmudict)
    print(json.dumps({"ok": not problems, "entries_checked": checked, "problems": problems}, ensure_ascii=False, indent=2))
    return 0 if not problems else 1


if __name__ == "__main__":
    sys.exit(main())
