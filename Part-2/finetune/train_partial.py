"""OmniVoice fine-tuning that fits next to other users' jobs on the shared GPU.

Same as `python -m omnivoice.cli.train` (omnivoice 0.2.1), except:
  - only the top --train-layers transformer layers, the final norm and the audio embeddings/heads are trained
    (about 143M of 613M parameters with 8 layers); the text embeddings and lower layers stay frozen;
  - gradient checkpointing on the LLM;
  - the optimizer sees only the trainable parameters.
Full fine-tuning needs ~10 GB for weights, gradients and AdamW state alone, which does not fit on the shared GPU.

usage: accelerate launch --num_processes 1 --mixed_precision bf16 train_partial.py \
         --train_config train_config.json --data_config data_config_<run>.json --output_dir exp/<run> [--train-layers 8]
"""
import argparse
import logging

import torch
from omnivoice.training.builder import build_dataloaders, build_model_and_tokenizer
from omnivoice.training.config import TrainingConfig
from omnivoice.training.trainer import OmniTrainer

log = logging.getLogger("train_partial")


class PartialTrainer(OmniTrainer):
    def create_optimizer_and_scheduler(self):
        """The parent's AdamW + scheduler, built over the trainable parameters only."""
        params = self.model.parameters
        self.model.parameters = lambda *a, **k: (p for p in params(*a, **k) if p.requires_grad)
        try:
            return super().create_optimizer_and_scheduler()
        finally:
            self.model.parameters = params


def freeze(model, n_layers):
    for p in model.parameters():
        p.requires_grad = False
    train = list(model.llm.layers[-n_layers:]) + [model.llm.norm, model.audio_embeddings, model.audio_heads]
    for m in train:
        for p in (m.parameters() if isinstance(m, torch.nn.Module) else [m]):
            p.requires_grad = True
    n = sum(p.numel() for p in model.parameters() if p.requires_grad)
    total = sum(p.numel() for p in model.parameters())
    log.warning(f"training {n / 1e6:.1f}M of {total / 1e6:.1f}M parameters (top {n_layers} layers + audio layers)")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--train_config", required=True)
    ap.add_argument("--data_config", required=True)
    ap.add_argument("--output_dir", required=True)
    ap.add_argument("--train-layers", type=int, default=8)
    a = ap.parse_args()
    config = TrainingConfig.from_json(a.train_config)
    config.output_dir, config.data_config = a.output_dir, a.data_config
    model, tokenizer = build_model_and_tokenizer(config)
    freeze(model, a.train_layers)
    if hasattr(model.llm, "gradient_checkpointing_enable"):
        model.llm.gradient_checkpointing_enable(gradient_checkpointing_kwargs={"use_reentrant": False})
    train_loader, eval_loader = build_dataloaders(config, tokenizer)
    PartialTrainer(model=model, config=config, train_dataloader=train_loader, eval_dataloader=eval_loader,
                   tokenizer=tokenizer).train()


if __name__ == "__main__":
    main()
