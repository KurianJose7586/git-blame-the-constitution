"""Sanshodhan v0's fine-tune (M2.md T27, decision 7): LoRA on the base model, the loss on the operations alone, on a
mixture of model/mix.py's files (E7: UK; UK and silver; all of them).

    uv run --no-project --with trl --with peft --with datasets model/train.py Qwen/Qwen3-1.7B out/models/uk \\
        out/train/uk.train.jsonl out/train/uk-rebuilt.train.jsonl --val out/train/uk.val.jsonl

The adapter is saved in OUT, for vLLM to serve (vllm serve BASE --enable-lora --lora-modules sanshodhan-v0=OUT) and
model/sanshodhan.py to ask; --full trains every weight instead, decision 7's fallback. An example longer than
--max-length tokens is left out, not cut: TRL would cut its end, which is the operations. It trains in bfloat16 on
an Ampere GPU or newer (the DGX's H200), in float16 on an older one (Kaggle's T4s), and on the CPU without a GPU,
which is for checking the script on a tiny model, not for training. On several GPUs, start it with
torchrun --nproc_per_node N model/train.py ...

A run longer than a session: --stop-at STEP leaves OUT/checkpoint-STEP and no adapter; the same command with --resume
that folder carries on to the end, the learning rate and the order of the examples as if it had never stopped.
"""
import argparse
import os
import tempfile

if rank := os.environ.get("LOCAL_RANK"):  # transformers checks its kernels' signatures through sigstore, whose cache two
    os.environ["XDG_DATA_HOME"] = f"{tempfile.gettempdir()}/data-{rank}"  # processes can't create at once (24 Dec's crash)

import torch  # noqa: E402
from datasets import load_dataset  # noqa: E402
from peft import LoraConfig, PeftModel  # noqa: E402
from transformers import AutoModelForCausalLM, AutoTokenizer, TrainerCallback  # noqa: E402
from trl import SFTConfig, SFTTrainer  # noqa: E402


def tokens(tokenizer, record):
    """An example's length in tokens, as the trainer will see it. return_dict=False: transformers 5 returns a dict by
    default, whose len() is its number of keys."""
    return len(tokenizer.apply_chat_template(record["prompt"] + record["completion"], tokenize=True, return_dict=False))


class StopAt(TrainerCallback):
    """By step, not by the clock: every GPU's process must stop at the same one."""
    def __init__(self, step):
        self.step = step

    def on_step_end(self, args, state, control, **kwargs):
        if state.global_step == self.step:
            control.should_save = control.should_training_stop = True


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("base", help="the base model, a Hugging Face ID or a folder")
    p.add_argument("out")
    p.add_argument("train", nargs="+", help="model/mix.py's training files: the mixture")
    p.add_argument("--val", nargs="*", default=[])
    p.add_argument("--max-length", type=int, default=4096)
    p.add_argument("--epochs", type=float, default=1)
    p.add_argument("--max-steps", type=int, default=-1)
    p.add_argument("--lr", type=float, default=2e-4)
    p.add_argument("--batch", type=int, default=4)
    p.add_argument("--accumulate", type=int, default=8)
    p.add_argument("--rank", type=int, default=16)
    p.add_argument("--full", action="store_true")
    p.add_argument("--adapter", help="a finished adapter to train further, instead of a new one")
    p.add_argument("--stop-at", type=int, help="stop at this step with a checkpoint")
    p.add_argument("--resume", help="a checkpoint folder to carry on from")
    a = p.parse_args(argv)

    tokenizer = AutoTokenizer.from_pretrained(a.base)
    fits = lambda r: tokens(tokenizer, r) <= a.max_length
    data = load_dataset("json", data_files={"train": a.train, **({"val": a.val} if a.val else {})})
    for name in data:
        before = len(data[name])
        data[name] = data[name].filter(fits)
        print(f"{name}: {len(data[name]):,} examples, {before - len(data[name]):,} longer than {a.max_length} tokens left out")

    gpu = torch.cuda.is_available()
    bf16 = gpu and torch.cuda.get_device_capability()[0] >= 8  # not is_bf16_supported(): it says yes to emulation
    dtype = torch.bfloat16 if bf16 else torch.float16 if gpu else torch.float32
    args = SFTConfig(output_dir=a.out, max_length=a.max_length, num_train_epochs=a.epochs, max_steps=a.max_steps,
                     learning_rate=a.lr if not a.full else a.lr / 10, per_device_train_batch_size=a.batch,
                     gradient_accumulation_steps=a.accumulate, gradient_checkpointing=True, warmup_steps=0.03,
                     completion_only_loss=True, eval_strategy="steps" if a.val else "no", eval_steps=500,
                     save_strategy="epoch", use_cpu=not gpu, bf16=bf16, fp16=gpu and not bf16, seed=27,
                     model_init_kwargs={"dtype": dtype}, gradient_checkpointing_kwargs={"use_reentrant": False},
                     ddp_find_unused_parameters=False)
    lora = None if a.full else LoraConfig(r=a.rank, lora_alpha=2 * a.rank, target_modules="all-linear", task_type="CAUSAL_LM")
    model = a.base
    if a.adapter:
        model = PeftModel.from_pretrained(AutoModelForCausalLM.from_pretrained(a.base, dtype=dtype), a.adapter, is_trainable=True)
        lora, args.model_init_kwargs = None, None  # both are for a model the trainer loads
    trainer = SFTTrainer(model=model, args=args, train_dataset=data["train"], eval_dataset=data.get("val"),
                         processing_class=tokenizer, peft_config=lora, callbacks=[StopAt(a.stop_at)])
    trainer.train(resume_from_checkpoint=a.resume)
    if trainer.state.global_step < trainer.state.max_steps:
        print(f"stopped at step {trainer.state.global_step} of {trainer.state.max_steps}: --resume its checkpoint to finish")
    else:
        trainer.save_model(a.out)


if __name__ == "__main__":
    main()
