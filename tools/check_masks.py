"""Static SFT boundary audit. No model load and no trajectory execution."""
import argparse
import importlib.metadata as metadata
import json
from pathlib import Path
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT/"src/vajra"))
from protocol import CFG, digest, fingerprint, need, rows, save_new
from run10 import encode


class SavedTokenizer:
    def __init__(self, template, tokenizer):
        from jinja2.sandbox import ImmutableSandboxedEnvironment
        from tokenizers import Tokenizer
        env = ImmutableSandboxedEnvironment(trim_blocks=True, lstrip_blocks=True,
                                          extensions=["jinja2.ext.loopcontrols"])
        self.template = env.from_string(template.decode())
        self.tokenizer = Tokenizer.from_str(tokenizer.decode())

    def apply_chat_template(self, chat, **kwargs):
        return self.template.render(messages=chat, **kwargs)

    def __call__(self, text, *, add_special_tokens):
        return {"input_ids":self.tokenizer.encode(text, add_special_tokens=add_special_tokens).ids}


def check(folder):
    archive = ROOT/"checkpoints/009/rejected/vajra_lora_rft_exp09.zip"
    train = ROOT/"datasets/009/stage1_verified_trajectories.jsonl"
    need(digest(archive) == CFG["adapter09_sha256"] and digest(train) == CFG["training_file_sha256"],
         "Different local snapshot")
    need(digest(folder/"chat_template.jinja") == "a4aee8afcf2e0711942cf848899be66016f8d14a889ff9ede07bca099c28f715"
         and digest(folder/"tokenizer.json") == "5f9e4d4901a92b997e463c1f46055088b6cca5ca61a6522d1b9f64c4bb81cb42",
         "Different pinned tokenizer assets")
    with zipfile.ZipFile(archive) as z:
        legacy = SavedTokenizer(z.read("chat_template.jinja"), z.read("tokenizer.json"))
    pinned = SavedTokenizer((folder/"chat_template.jinja").read_bytes(), (folder/"tokenizer.json").read_bytes())
    examples = rows(train)
    batch = [encode(pinned, x) for x in examples]
    lengths = [len(ids) for ids, _ in batch]
    targets = [len(labels)-labels.count(-100) for _, labels in batch]
    need(len(batch) == 126 and min(targets)>0 and max(lengths)<=2048, "Bad training masks")
    need(fingerprint(batch) == CFG["encoding_sha256"], "Encoding drift")
    differences = [x["task_id"] for x,b in zip(examples,batch) if encode(legacy,x) != b]
    need(not differences, f"Archived tokenizer differs on: {differences}")
    return dict(revision=CFG["revision"], versions={p:metadata.version(p) for p in ("jinja2","tokenizers")},
                n=len(batch), total_tokens_range=[min(lengths),max(lengths)],
                supervised_tokens_range=[min(targets),max(targets)], encoding_sha256=fingerprint(batch),
                legacy_differences=differences)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pinned-dir", type=Path,
                        default=ROOT/".jarvis/research/exp10/references"/CFG["revision"])
    parser.add_argument("--out", type=Path)
    args = parser.parse_args()
    report = check(args.pinned_dir)
    if args.out:
        save_new(args.out, report)
    print(json.dumps(report, indent=2))
