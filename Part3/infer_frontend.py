"""Run the fine-tuned frontend (+ verifier) on dev/test replies, or measure exact match on val.

python infer_frontend.py --adapter lora_out --inputs dev_set/hi_en.jsonl dev_set/ta_en.jsonl --out outputs/model_rewrites.jsonl
python infer_frontend.py --adapter lora_out --val data/val.jsonl --n 400        # exact match vs targets, model vs rules

Output rows match rules_frontend.py, so synthesize.py / score.py work unchanged:
  {"id","pair","raw","rewrite","model_rewrite","verified","why","llm_seconds"}
"rewrite" is the verified output (model, or rules v3 when the model fails a check); "model_rewrite" is the raw model output.
"""
import argparse, json, os, time
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")
import torch
from transformers import AutoModelForCausalLM, AutoTokenizer
from peft import PeftModel
from train_lora import BASE, BASE_REVISION, prompt_ids, ACTIVE
import verifier as V
import rules_frontend as R


def load(adapter):
    tok = AutoTokenizer.from_pretrained(adapter)
    tok.padding_side = "left"
    tok.pad_token = tok.pad_token or tok.eos_token
    model = AutoModelForCausalLM.from_pretrained(BASE, revision=BASE_REVISION, torch_dtype=torch.float16, device_map={"": 0})
    model = PeftModel.from_pretrained(model, adapter).merge_and_unload().eval()
    return tok, model


@torch.no_grad()
def generate(tok, model, items, bs):
    """items: list of (raw, pair). Returns outputs and seconds per item (batch time / batch size)."""
    outs, secs = [], []
    order = sorted(range(len(items)), key=lambda i: len(items[i][0]))
    res = [None] * len(items); tsec = [0.0] * len(items)
    for k in range(0, len(order), bs):
        idx = order[k:k + bs]
        ids = [prompt_ids(tok, items[i][0], items[i][1]) for i in idx]
        L = max(map(len, ids))
        inp = torch.tensor([[tok.pad_token_id] * (L - len(x)) + x for x in ids]).to(model.device)
        att = torch.tensor([[0] * (L - len(x)) + [1] * len(x) for x in ids]).to(model.device)
        max_new = min(1024, 4 * max(len(tok(items[i][0])["input_ids"]) for i in idx) + 64)
        torch.cuda.synchronize(); t0 = time.perf_counter()
        gen = model.generate(input_ids=inp, attention_mask=att, max_new_tokens=max_new, do_sample=False,
                             pad_token_id=tok.pad_token_id, eos_token_id=tok.eos_token_id)
        torch.cuda.synchronize(); dt = (time.perf_counter() - t0) / len(idx)
        for j, i in enumerate(idx):
            res[i] = tok.decode(gen[j, L:], skip_special_tokens=True).strip(); tsec[i] = dt
    return res, tsec


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--adapter", default="lora_out")
    ap.add_argument("--inputs", nargs="*")
    ap.add_argument("--out")
    ap.add_argument("--val")
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--bs", type=int, default=16)
    a = ap.parse_args()
    R.ID_DIGIT_LANG["ta"] = "ta"
    sp = os.path.join(a.adapter, "system_prompt.txt")
    if os.path.exists(sp): ACTIVE[0] = open(sp, encoding="utf-8").read()     # use the prompt the adapter was trained with
    V.TRANSLIT[0] = "romanised Hindi" in ACTIVE[0]
    tok, model = load(a.adapter)

    if a.val:
        rows = [json.loads(l) for l in open(a.val, encoding="utf-8")][:a.n]
        outs, _ = generate(tok, model, [(r["raw"], r["pair"]) for r in rows], a.bs)
        em = {"model": 0, "model+verifier": 0, "rules": 0}; passed = 0
        for r, o in zip(rows, outs):
            L = "hi" if r["pair"] == "hi-en" else "ta"
            v, ok, _ = V.verified(r["raw"], o, L)
            em["model"] += o == r["spoken"]; em["model+verifier"] += v == r["spoken"]
            em["rules"] += R.rewrite(r["raw"], L) == r["spoken"]; passed += ok
        print({k: round(v / len(rows), 4) for k, v in em.items()}, "verifier pass rate", round(passed / len(rows), 4))
        return

    rows = [json.loads(l) for p in a.inputs for l in open(p, encoding="utf-8") if l.strip()]
    outs, secs = generate(tok, model, [(r["text"], r.get("pair") or r["id"][:2] + "-en") for r in rows], a.bs)
    n_ok = 0
    with open(a.out, "w", encoding="utf-8") as f:
        for r, o, s in zip(rows, outs, secs):
            L = "hi" if (r.get("pair") or r["id"]).startswith("hi") else "ta"
            v, ok, why = V.verified(r["text"], o, L); n_ok += ok
            f.write(json.dumps({"id": r["id"], "pair": r.get("pair"), "raw": r["text"], "rewrite": v, "model_rewrite": o,
                                "verified": ok, "why": why, "llm_seconds": round(s, 3)}, ensure_ascii=False) + "\n")
    print(f"wrote {a.out}: {len(rows)} replies, model output kept for {n_ok} ({n_ok / len(rows):.0%}), "
          f"rules fallback for {len(rows) - n_ok}; median {sorted(secs)[len(secs) // 2]:.2f} s per reply (batched)")


if __name__ == "__main__":
    main()
