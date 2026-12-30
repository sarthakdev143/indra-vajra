"""MI300X only. Generate paired outputs. No benchmark tests or candidate execution."""
import argparse
import importlib.metadata as packages
import json
from pathlib import Path
import random
import re
import time
import zipfile
from protocol import (BASE, HERE, ADAPTER, CFG, IDS, check_controls, digest, extract, fingerprint,
                      need, read, rows, save_new)

SEED = CFG["seed"]
MAX_TOKENS = CFG["max_new_tokens"]
SYSTEM = ("You are an expert Python engineer. Solve the function cleanly and accurately. "
          "Handle all edge cases (empty inputs, single elements, negatives, duplicates, boundary values). "
          "Return the complete Python function inside a single ```python ... ``` code block.")
CONFIG = dict(r=16, lora_alpha=32, lora_dropout=0.05, bias="none", task_type="CAUSAL_LM",
              target_modules=["q_proj","k_proj","v_proj","o_proj","gate_proj","up_proj","down_proj"])
LR = CFG["lr"]
ACCUM = CFG["accum"]


def prompt(t):
    return f"Write a Python function named {t['entry_point']}.\n\n{t['prompt']}"


def messages(user):
    return [{"role":"system","content":SYSTEM}, {"role":"user","content":user}]


def render(tok, chat, generation):
    return tok.apply_chat_template(chat, tokenize=False, add_generation_prompt=generation,
                                   enable_thinking=False)


def encode(tok, x, limit=2048):
    chat = messages("Complete the following Python function:\n\n```python\n"+x["prompt"]+"\n```")
    answer = "```python\n"+x["chosen_code"]+"\n```"
    prefix = render(tok, chat, True)
    full = render(tok, chat + [{"role":"assistant","content":answer}], False)
    tokens = lambda text: tok(text, add_special_tokens=False)["input_ids"]
    p, f = tokens(prefix), tokens(full)
    k = x["task_id"]
    need(prefix and full.startswith(prefix+answer) and f[:len(p)] == p, f"Template mismatch {k}")
    need(len(p) < len(f) <= limit, f"Empty target or overlength {k} ({len(f)}). Review before training.")
    return f, [-100]*len(p) + f[len(p):]


def windows(items, size=ACCUM):
    need(items and size > 0, "Invalid accumulation window")
    for start in range(0, len(items), size):
        yield items[start:start+size]


def check_replay(receipt, controls):
    need(set(receipt) == {"manifest","controls","generator","revision","scored_pairs",
                          "pairs_sha256","runtime","base_outputs"}, "Unexpected replay fields")
    for name in ("pairs_sha256", "runtime", "base_outputs"):
        need(re.fullmatch("[0-9a-f]{64}", receipt[name]), "Invalid replay fingerprint")
    need(receipt["manifest"] == controls["manifest"] and receipt["controls"] == fingerprint(controls)
         and receipt["generator"] == digest(HERE/"run10.py") and receipt["revision"] == CFG["revision"]
         and receipt["scored_pairs"] == len(IDS),
         "Require completed, scored replay under this protocol before training")


def runtime(info):
    return fingerprint({k:info[k] for k in ("packages","torch","hip","gpu","model_class","template_sha256")})


def verify_loaded(model, path):
    """A valid ZIP does not prove PEFT matched the keys of this base architecture."""
    import torch
    from peft import get_peft_model_state_dict
    from safetensors import safe_open
    state = get_peft_model_state_dict(model, save_embedding_layers=False)
    with safe_open(str(path), framework="pt", device="cpu") as stored:
        need(set(stored.keys()) == set(state) and len(state) == 256, "Adapter key mismatch")
        for name, tensor in state.items():
            original = stored.get_tensor(name)
            need(original.dtype == tensor.dtype and torch.equal(original, tensor.detach().cpu()),
                 f"Adapter failed exact round trip: {name}")


def train(model, tok, examples, out):
    import torch
    from peft import get_peft_model, LoraConfig
    from transformers import get_cosine_schedule_with_warmup
    batch = [encode(tok, x) for x in examples]
    need(fingerprint(batch) == CFG["encoding_sha256"], "Runtime token IDs or labels differ from preflight")
    random.Random(SEED).shuffle(batch)
    groups = list(windows(batch))
    n = len(groups)
    model = get_peft_model(model, LoraConfig(**CONFIG))
    model.train()
    weights = [p for p in model.parameters() if p.requires_grad]
    need(sum(w.numel() for w in weights) == CFG["adapter_parameters"], "Unexpected trainable parameter set")
    optimizer = torch.optim.AdamW(weights, lr=LR, weight_decay=0.01)
    scheduler = get_cosine_schedule_with_warmup(optimizer, max(1,n//10), n)
    loss_sum = 0.0
    start = time.monotonic()
    for step, group in enumerate(groups, 1):
        optimizer.zero_grad(set_to_none=True)
        step_loss = 0.0
        step_lr = optimizer.param_groups[0]["lr"]
        for ids, labels in group:
            make = lambda a: torch.tensor([a], device=model.device, dtype=torch.long)
            loss = model(input_ids=make(ids), labels=make(labels), use_cache=False).loss
            need(torch.isfinite(loss).item(), f"Non-finite loss on update {step}")
            (loss/len(group)).backward()
            step_loss += loss.detach().item()
        loss_sum += step_loss
        norm = torch.nn.utils.clip_grad_norm_(weights, 1.0, error_if_nonfinite=True)
        optimizer.step()
        scheduler.step()
        print(f"Update {step}/{n} examples={len(group)} lr={step_lr:.8g} "
              f"loss={step_loss/len(group):.6g} grad_norm={norm.item():.6g}", flush=True)
    optimizer.zero_grad(set_to_none=True)
    model.save_pretrained(out/"adapter", safe_serialization=True)
    tok.save_pretrained(out/"adapter")
    return model, dict(steps=n, epochs=1, mean_example_loss=loss_sum/len(batch), examples=len(batch),
                       final_window=len(groups[-1]), warmup_steps=max(1,n//10), encoding_sha256=CFG["encoding_sha256"],
                       peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                       seed=SEED, lr=LR, rescue_weight=1, accum=ACCUM, lora=CONFIG,
                       seconds=round(time.monotonic()-start, 2))


def generate(model, tok, text):
    import torch
    start = time.monotonic()
    formatted = render(tok, messages(text), True)
    args = tok(formatted, return_tensors="pt", add_special_tokens=False).to(model.device)
    with torch.inference_mode():
        response = model.generate(**args, do_sample=False, num_beams=1, max_new_tokens=MAX_TOKENS,
                                  pad_token_id=tok.eos_token_id)
    answer = response[0, args["input_ids"].shape[-1]:]
    raw = tok.decode(answer, skip_special_tokens=True)
    return dict(raw=raw, solution=extract(raw), tokens=len(answer), hit_limit=len(answer)==MAX_TOKENS,
                seconds=round(time.monotonic()-start, 4))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("mode", choices=["replay","train"])
    ap.add_argument("--revision", required=True, help="Full immutable base commit")
    ap.add_argument("--manifest", type=Path, default=Path("dev40.json"))
    ap.add_argument("--digest", required=True, help="Reviewed public manifest digest from offline smoke")
    ap.add_argument("--controls", type=Path, default=Path("smoke.json"))
    ap.add_argument("--replay-receipt", type=Path, default=Path("replay-receipt.json"))
    ap.add_argument("--out", required=True, type=Path, help="New directory")
    ap.add_argument("--archive", type=Path, default=Path("vajra_lora_rft_exp09.zip"))
    ap.add_argument("--data", type=Path, default=Path("stage1_verified_trajectories.jsonl"))
    a = ap.parse_args(argv)
    need(re.fullmatch("[0-9a-f]{40}", a.revision) and a.revision == CFG["revision"], "Wrong base revision")
    need(not a.out.exists(), "Output directory already exists")
    m, controls = read(a.manifest), read(a.controls)
    check_controls(m, controls)
    tag = fingerprint(m)
    need(tag == a.digest, "Unexpected dev manifest")
    if a.mode == "replay":
        need(digest(a.archive) == ADAPTER, "Wrong archive")
    else:
        replay = read(a.replay_receipt)
        check_replay(replay, controls)
        examples = rows(a.data)
        need(len(examples) == 126 and digest(a.data) == CFG["training_file_sha256"]
             and fingerprint(examples) == CFG["training_rows_sha256"],
             "Training pool changed. Review it as a new experiment.")
    import torch
    need(torch.version.hip and torch.cuda.is_available(), "Needs preinstalled ROCm PyTorch")
    props = torch.cuda.get_device_properties(0)
    import transformers
    from peft import PeftModel
    torch.manual_seed(SEED)
    random.seed(SEED)
    out = a.out
    out.mkdir(parents=True, exist_ok=False)
    start = time.monotonic()
    metadata = dict(manifest=tag, controls=controls, mode=a.mode, base=BASE, revision=a.revision, precision="bf16",
                    gpu=props.name or torch.cuda.get_device_name(0) or "unnamed ROCm",
                    vram_gib=round(props.total_memory/2**30,2), hip=torch.version.hip,
                    torch=str(torch.__version__), seed=SEED, max_new_tokens=MAX_TOKENS,
                    system=SYSTEM, decoding=dict(do_sample=False, num_beams=1, enable_thinking=False),
                    scripts={p:digest(HERE/p) for p in ("run10.py","protocol.py")},
                    packages={k:packages.version(k) for k in ("peft","transformers","accelerate",
                                                            "huggingface_hub","tokenizers")})
    print(metadata, flush=True)
    save_new(out/"start.json", metadata)
    kw = dict(revision=a.revision, trust_remote_code=False)
    tok = transformers.AutoTokenizer.from_pretrained(BASE, **kw)
    if tok.pad_token is None:
        tok.pad_token = tok.eos_token
    metadata["template_sha256"] = fingerprint(tok.chat_template)
    loader = dict(dtype=torch.bfloat16, device_map={"":0}, **kw)
    try:
        model = transformers.AutoModelForCausalLM.from_pretrained(BASE, **loader)
    except ValueError as exc:
        if "configuration class" not in str(exc).lower():
            raise
        model = transformers.AutoModelForImageTextToText.from_pretrained(BASE, **loader)
    metadata["model_class"] = type(model).__name__
    if a.mode == "replay":
        local = out / "source09"
        local.mkdir()
        with zipfile.ZipFile(a.archive) as z:
            for filename in ("adapter_config.json", "adapter_model.safetensors"):
                (local/filename).write_bytes(z.read(filename))
        model = PeftModel.from_pretrained(model, str(local.resolve()), is_trainable=False)
        verify_loaded(model, local/"adapter_model.safetensors")
        metadata["archive_sha256"] = ADAPTER
        metadata["legacy_revision_unknown"] = True
    else:
        need(runtime(metadata) == replay["runtime"], "Replay runtime changed; compare under one setup")
        metadata["replay_receipt"] = replay
        model, stats = train(model, tok, examples, out)
        metadata.update(training=stats, trajectories_sha256=digest(a.data),
                        adapter_sha256=digest(out/"adapter"/"adapter_model.safetensors"))
    model.eval()
    save_new(out/"run.json", metadata)
    with (out/"pairs.jsonl").open("x", encoding="utf-8", newline="\n") as f:
        for i,t in enumerate(m["prompts"], 1):
            text = prompt(t)
            with model.disable_adapter():
                base = generate(model, tok, text)
            adapter = generate(model, tok, text)
            item = dict(task_id=t["task_id"], manifest=tag, prompt=text, base=base, adapter=adapter)
            f.write(json.dumps(item, ensure_ascii=True)+"\n")
            f.flush()
            print(f"Saved {i}/{len(m['prompts'])} pairs", flush=True)
    save_new(out/"complete.json", dict(manifest=tag, pairs_sha256=digest(out/"pairs.jsonl"),
                                       run_sha256=digest(out/"run.json"),
                                       peak_allocated_bytes=torch.cuda.max_memory_allocated(),
                                       peak_reserved_bytes=torch.cuda.max_memory_reserved(),
                                       elapsed_s=round(time.monotonic()-start,2)))
    print("Generation finished. Transfer outputs and score on the isolated CPU worker.", flush=True)


if __name__ == "__main__":
    main()
