"""Released part4/clips.csv -> the column names the frozen Part4/evaluate.py reads.
Only renames: pooled_id -> clip_id (bare clip IDs repeat across teams), corpus_audio -> audio_path,
corpus_reference_audio -> reference_audio_path. language, text, target_word and contrast are copied unchanged, and
rows keep their order. Paths stay relative to the working folder; pass it to evaluate.py as --audio-root.
usage: python convert_clips.py <working folder>/part4/clips.csv <out csv>"""
import csv, sys
src, dst = sys.argv[1], sys.argv[2]
rows = list(csv.DictReader(open(src, encoding="utf-8-sig", newline="")))
keep = ["language", "text", "target_word", "contrast"]
out = [{"clip_id": r["pooled_id"], "audio_path": r["corpus_audio"], "reference_audio_path": r["corpus_reference_audio"],
        **{k: r[k] for k in keep}} for r in rows]
assert len({r["clip_id"] for r in out}) == len(out), "pooled IDs must be unique"
with open(dst, "w", encoding="utf-8", newline="") as f:
    w = csv.DictWriter(f, ["clip_id", "audio_path", "language", "text", "reference_audio_path", "target_word", "contrast"],
                       lineterminator="\n")
    w.writeheader(); w.writerows(out)
back = list(csv.DictReader(open(dst, encoding="utf-8", newline="")))
assert all(b["clip_id"] == r["pooled_id"] and all(b[k] == r[k] for k in keep) for b, r in zip(back, rows)), "changed"
print(f"wrote {dst}: {len(out)} clips")
