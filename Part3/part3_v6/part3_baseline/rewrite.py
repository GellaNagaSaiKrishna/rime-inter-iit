"""Part 3 scored baseline, stage 1: the prompted LLM rewrite (Appendix C).

Frozen settings, straight from the PS:
  * model sarvamai/sarvam-m at revision 01534a53c46f2788e392dbb3d994e0fa8f04d3fd
  * 4-bit or higher precision (default here: bitsandbytes NF4; --precision bf16 if you have ~50 GB VRAM)
  * prompt = prompt_appendix_c.txt, sent as the ONLY user message, no system message,
    model's own chat template unchanged, thinking mode OFF
  * greedy decoding: do_sample=False, num_beams=1, repetition_penalty=1.0, max_new_tokens=1024
  * output = only the newly generated tokens, decoded with special tokens removed, passed on unchanged

Usage:
  python rewrite.py --inputs dev_set/hi_en.jsonl dev_set/ta_en.jsonl --out outputs/baseline_rewrites.jsonl
Input jsonl rows need at least {"id": ..., "text": ...}.
"""
import argparse, hashlib, json, os, platform, time

MODEL_ID = "sarvamai/sarvam-m"
REVISION = "01534a53c46f2788e392dbb3d994e0fa8f04d3fd"
GEN_KW = dict(do_sample=False, num_beams=1, repetition_penalty=1.0, max_new_tokens=1024)


def load_prompt(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--inputs", nargs="+", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--prompt", default=os.path.join(os.path.dirname(__file__), "prompt_appendix_c.txt"))
    ap.add_argument("--precision", choices=["nf4", "int8", "bf16"], default="nf4")
    ap.add_argument("--limit", type=int, default=None, help="only first N rows (smoke test)")
    args = ap.parse_args()

    import torch
    import transformers
    from transformers import AutoModelForCausalLM, AutoTokenizer, BitsAndBytesConfig

    prompt_tmpl = load_prompt(args.prompt)
    assert "{reply}" in prompt_tmpl

    tok = AutoTokenizer.from_pretrained(MODEL_ID, revision=REVISION)
    qcfg = None
    if args.precision == "nf4":
        qcfg = BitsAndBytesConfig(load_in_4bit=True, bnb_4bit_quant_type="nf4",
                                  bnb_4bit_compute_dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16)
    elif args.precision == "int8":
        qcfg = BitsAndBytesConfig(load_in_8bit=True)
    model = AutoModelForCausalLM.from_pretrained(
        MODEL_ID, revision=REVISION, device_map="auto", quantization_config=qcfg,
        torch_dtype=torch.bfloat16 if torch.cuda.is_bf16_supported() else torch.float16)
    model.eval()
    torch.manual_seed(0)

    # audit: the exact string the model sees for a dummy reply (check it has no system prompt and no thinking)
    chat_example = tok.apply_chat_template([{"role": "user", "content": prompt_tmpl.replace("{reply}", "<REPLY>")}],
                                           tokenize=False, add_generation_prompt=True, enable_thinking=False)
    print("---- rendered chat template ----\n" + chat_example + "\n--------------------------------")

    rows = []
    for p in args.inputs:
        with open(p, encoding="utf-8") as f:
            rows += [json.loads(l) for l in f if l.strip()]
    if args.limit:
        rows = rows[: args.limit]

    os.makedirs(os.path.dirname(os.path.abspath(args.out)), exist_ok=True)
    # Resume: keep replies already written (one flushed line each) and only generate the rest.
    done = set()
    if os.path.exists(args.out):
        with open(args.out, encoding="utf-8") as f:
            for l in f:
                try:
                    done.add(json.loads(l)["id"])
                except (json.JSONDecodeError, KeyError):
                    pass                      # a line cut off by a crash is ignored and regenerated
        with open(args.out, encoding="utf-8") as f:
            good = [l for l in f if l.strip() and l.endswith("\n")]
        with open(args.out, "w", encoding="utf-8") as f:   # drop a trailing partial line, if any
            f.writelines(good)
        print(f"resuming: {len(done)} of {len(rows)} replies already done")
    with open(args.out, "a", encoding="utf-8") as fo:
        for r in rows:
            if r["id"] in done:
                continue
            messages = [{"role": "user", "content": prompt_tmpl.replace("{reply}", r["text"])}]
            chat = tok.apply_chat_template(messages, tokenize=False, add_generation_prompt=True,
                                           enable_thinking=False)
            enc = tok(chat, return_tensors="pt", add_special_tokens=False).to(model.device)
            if torch.cuda.is_available():
                torch.cuda.synchronize()
            t0 = time.perf_counter()
            with torch.no_grad():
                out = model.generate(**enc, **GEN_KW, pad_token_id=tok.eos_token_id)
            if torch.cuda.is_available():
                torch.cuda.synchronize()
            dt = time.perf_counter() - t0
            new_ids = out[0, enc["input_ids"].shape[1]:]
            rewrite = tok.decode(new_ids, skip_special_tokens=True)  # passed on UNCHANGED
            rec = {"id": r["id"], "pair": r.get("pair"), "raw": r["text"], "rewrite": rewrite,
                   "llm_seconds": round(dt, 3), "new_tokens": int(new_ids.shape[0])}
            fo.write(json.dumps(rec, ensure_ascii=False) + "\n")
            fo.flush()
            print(f"[{r['id']}] {dt:.1f}s  {rewrite[:90]!r}")

    meta = {"model": MODEL_ID, "revision": REVISION, "precision": args.precision, "gen_kwargs": GEN_KW,
            "enable_thinking": False, "system_message": None,
            "prompt_sha256": hashlib.sha256(prompt_tmpl.encode("utf-8")).hexdigest(),
            "transformers": transformers.__version__, "torch": torch.__version__,
            "gpu": torch.cuda.get_device_name(0) if torch.cuda.is_available() else None,
            "python": platform.python_version(), "n_rows": len(rows), "chat_example": chat_example}
    with open(args.out + ".meta.json", "w") as f:
        json.dump(meta, f, indent=2)
    print(json.dumps(meta, indent=2))


if __name__ == "__main__":
    main()
