"""Fine-tune Qwen2.5-1.5B-Instruct with LoRA on (raw, spoken) pairs. Runs on one Kaggle T4 (fp16).

python train_lora.py --train data/train.jsonl --val data/val.jsonl --out lora_out --max_train 24000
Loss is computed on the spoken reply only. The adapter (about 70 MB) is saved to --out.
"""
import argparse, json, os, random, time
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")   # one T4; avoids DataParallel on Kaggle T4x2
import torch
from torch.utils.data import Dataset
from transformers import (AutoModelForCausalLM, AutoTokenizer, Trainer, TrainingArguments, set_seed,
                          DataCollatorForSeq2Seq)
from peft import LoraConfig, get_peft_model

BASE = "Qwen/Qwen2.5-1.5B-Instruct"
BASE_REVISION = "989aa7980e4cf806f80c7fef2b1adb7bc71aa306"   # pinned (last change 2024-09-25)
SYSTEM = ("Rewrite the agent reply so a text-to-speech voice reads it correctly. Write every amount, date, time, "
          "number and ID as spoken words: Hindi number words for Hindi-English replies, Tamil number words for "
          "Tamil-English replies, IDs letter by letter and digit by digit. Keep every other word exactly as it is. "
          "Never translate.")


SYSTEM_V6 = SYSTEM.replace("Keep every other word exactly as it is.",
                           "Write romanised Hindi words in Devanagari and keep English words as they are.")
ACTIVE = [SYSTEM]


def prompt_ids(tok, raw, pair):
    msgs = [{"role": "system", "content": ACTIVE[0]}, {"role": "user", "content": f"[{pair}] {raw}"}]
    return tok.apply_chat_template(msgs, add_generation_prompt=True, tokenize=True)


class Pairs(Dataset):
    def __init__(self, rows, tok, max_len):
        self.items = []
        for r in rows:
            p = prompt_ids(tok, r["raw"], r["pair"])
            t = tok(r["spoken"] + tok.eos_token, add_special_tokens=False)["input_ids"]
            if len(p) + len(t) > max_len: continue
            self.items.append({"input_ids": p + t, "attention_mask": [1] * (len(p) + len(t)),
                               "labels": [-100] * len(p) + t})

    def __len__(self): return len(self.items)
    def __getitem__(self, i): return self.items[i]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train", default="data/train.jsonl")
    ap.add_argument("--val", default="data/val.jsonl")
    ap.add_argument("--out", default="lora_out")
    ap.add_argument("--max_train", type=int, default=24000)
    ap.add_argument("--max_len", type=int, default=768)
    ap.add_argument("--epochs", type=float, default=1.0)
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--bs", type=int, default=4)
    ap.add_argument("--accum", type=int, default=4)
    ap.add_argument("--seed", type=int, default=42, help="seeds LoRA init and training (Trainer default)")
    ap.add_argument("--v6", action="store_true", help="targets have Hindi words in Devanagari (gen_data.py --translit)")
    a = ap.parse_args()
    if a.v6: ACTIVE[0] = SYSTEM_V6
    os.makedirs(a.out, exist_ok=True)
    open(os.path.join(a.out, "system_prompt.txt"), "w", encoding="utf-8").write(ACTIVE[0])

    set_seed(a.seed)
    tok = AutoTokenizer.from_pretrained(BASE, revision=BASE_REVISION)
    tok.pad_token = tok.pad_token or tok.eos_token
    rows = [json.loads(l) for l in open(a.train, encoding="utf-8")]
    random.Random(0).shuffle(rows)
    train = Pairs(rows[:a.max_train], tok, a.max_len)
    val = Pairs([json.loads(l) for l in open(a.val, encoding="utf-8")][:300], tok, a.max_len)
    lens = sorted(len(x["input_ids"]) for x in train.items)
    print(f"train {len(train)} (dropped {min(a.max_train, len(rows)) - len(train)} over {a.max_len} tokens), val {len(val)}; "
          f"tokens median {lens[len(lens) // 2]}, p95 {lens[int(len(lens) * .95)]}")

    model = AutoModelForCausalLM.from_pretrained(BASE, revision=BASE_REVISION, torch_dtype=torch.float16, device_map={"": 0})
    model.gradient_checkpointing_enable()
    model.enable_input_require_grads()
    model = get_peft_model(model, LoraConfig(r=16, lora_alpha=32, lora_dropout=0.05, task_type="CAUSAL_LM",
                                             target_modules=["q_proj", "k_proj", "v_proj", "o_proj",
                                                             "gate_proj", "up_proj", "down_proj"]))
    for p in model.parameters():                       # keep trainable LoRA weights in fp32 for stable fp16 training
        if p.requires_grad: p.data = p.data.float()
    model.print_trainable_parameters()

    args = TrainingArguments(output_dir=a.out, per_device_train_batch_size=a.bs, per_device_eval_batch_size=a.bs,
                             gradient_accumulation_steps=a.accum, num_train_epochs=a.epochs, learning_rate=a.lr,
                             lr_scheduler_type="cosine", warmup_ratio=0.03, fp16=True, logging_steps=25,
                             eval_strategy="steps", eval_steps=250, save_strategy="steps", save_steps=250,
                             save_total_limit=2, report_to="none", group_by_length=True,
                             gradient_checkpointing=True, gradient_checkpointing_kwargs={"use_reentrant": False},
                             dataloader_num_workers=2, seed=a.seed)
    t0 = time.time()
    trainer = Trainer(model=model, args=args, train_dataset=train, eval_dataset=val,
                      data_collator=DataCollatorForSeq2Seq(tok, padding=True, label_pad_token_id=-100))
    resume = any(p.name.startswith("checkpoint-") for p in __import__("pathlib").Path(a.out).glob("checkpoint-*"))
    trainer.train(resume_from_checkpoint=True if resume else None)
    model.save_pretrained(a.out); tok.save_pretrained(a.out)
    hours = (time.time() - t0) / 3600
    json.dump({"base": BASE, "v6": a.v6, "train_pairs": len(train), "gpu_hours": round(hours, 3), "gpu": "1x T4"},
              open(f"{a.out}/train_info.json", "w"), indent=1)
    print(f"saved adapter to {a.out}; training took {hours:.2f} GPU-hours")


if __name__ == "__main__":
    main()
