"""Build the one-task ARC probe notebook from the verified qualification cells."""

from __future__ import annotations

import json
from pathlib import Path


HERE = Path(__file__).resolve().parent
QUAL = HERE.parent / "candidate-a-stage-a-qualification" / "candidate-a-stage-a-qualification.ipynb"
CHALLENGES = Path(r"C:\dev\arc-prize-2026\arc-agi-2\Data\arc-prize-2026-arc-agi-2-data\arc-agi_training_challenges.json")


def source_of(cell: dict) -> str:
    source = cell["source"]
    return source if isinstance(source, str) else "".join(source)


def code(source: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source if source.endswith("\n") else source + "\n",
    }


def main() -> None:
    qual = json.loads(QUAL.read_text(encoding="utf-8"))
    challenges = json.loads(CHALLENGES.read_text(encoding="utf-8"))
    task_ids = ["00576224", "0d3d703e", "0c786b71", "1e0a9b12", "08ed6ac7"]
    tasks = {
        task_id: {"train": challenges[task_id]["train"], "test": [{"input": item["input"]} for item in challenges[task_id]["test"]]}
        for task_id in task_ids
    }
    tasks_literal = json.dumps(tasks, separators=(",", ":"))
    arc = f"""
import json
import time
from pathlib import Path

TASKS = json.loads({tasks_literal!r})
MAX_NEW_TOKENS = 512

def render(task):
    lines = [
        "Solve this ARC task. Each grid is a JSON array of integer rows. Colors are 0-9.",
        "Reply with only the test output grid as a JSON array of arrays.",
    ]
    for index, pair in enumerate(task["train"], start=1):
        lines.append("Example %s input: %s" % (index, json.dumps(pair["input"], separators=(",", ":"))))
        lines.append("Example %s output: %s" % (index, json.dumps(pair["output"], separators=(",", ":"))))
    lines.append("Test input: " + json.dumps(task["test"][0]["input"], separators=(",", ":")))
    lines.append("Test output:")
    return "\\n".join(lines)

def find_model():
    root = Path("/kaggle/input")
    found = []
    for path in root.rglob("model.safetensors.index.json"):
        if path.is_file() and (path.parent / "config.json").is_file():
            found.append(path.parent)
    if len(found) != 1:
        raise RuntimeError("expected one model directory, found %s" % len(found))
    return found[0]

out = Path("/kaggle/working/candidate_a_arc_probe.json")
report = {{"exposed": True, "max_new_tokens": MAX_NEW_TOKENS, "do_sample": False, "tasks": []}}
try:
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer
    model_dir = find_model()
    report["model_dir"] = str(model_dir)
    tokenizer = AutoTokenizer.from_pretrained(model_dir, local_files_only=True, trust_remote_code=False)
    started = time.perf_counter()
    model = AutoModelForCausalLM.from_pretrained(
        model_dir,
        device_map={{"": 0}},
        torch_dtype="auto",
        local_files_only=True,
        trust_remote_code=False,
        low_cpu_mem_usage=True,
    )
    if torch.cuda.is_available():
        torch.cuda.synchronize()
    report["load_seconds"] = time.perf_counter() - started
    report["model_class"] = type(model).__name__
    model.eval()
    for task_id, task in TASKS.items():
        record = {{"task_id": task_id}}
        prompt = render(task)
        record["prompt_sha256"] = __import__("hashlib").sha256(prompt.encode("utf-8")).hexdigest()
        rendered = tokenizer.apply_chat_template(
            [{{"role": "user", "content": prompt}}],
            tokenize=False,
            add_generation_prompt=True,
        )
        inputs = tokenizer([rendered], return_tensors="pt")
        inputs = inputs.to(next(model.parameters()).device)
        torch.manual_seed(0)
        if torch.cuda.is_available():
            torch.cuda.manual_seed_all(0)
        started = time.perf_counter()
        with torch.inference_mode():
            output_ids = model.generate(
                **inputs,
                do_sample=False,
                max_new_tokens=MAX_NEW_TOKENS,
                num_beams=1,
                use_cache=True,
            )
        if torch.cuda.is_available():
            torch.cuda.synchronize()
        record["generation_seconds"] = time.perf_counter() - started
        new_ids = output_ids[0, inputs["input_ids"].shape[1]:]
        text = tokenizer.decode(new_ids, skip_special_tokens=True)
        record["decoded_output"] = text
        record["generated_token_count"] = int(new_ids.shape[0])
        start = text.find("[")
        parsed = None
        if start >= 0:
            try:
                parsed, _end = json.JSONDecoder().raw_decode(text[start:])
            except json.JSONDecodeError:
                parsed = None
        record["parsed_grid"] = parsed if isinstance(parsed, list) else None
        record["parse_ok"] = isinstance(parsed, list)
        report["tasks"].append(record)
        print(task_id, "parse_ok", record["parse_ok"], "tokens", record["generated_token_count"])
    report["status"] = "generated"
except Exception as exc:
    report["status"] = "failed"
    report["error"] = "%s: %s" % (type(exc).__name__, exc)
out.write_text(json.dumps(report, indent=2, ensure_ascii=False) + "\\n", encoding="utf-8")
print(report.get("status"), report.get("error", ""))
if report["status"] != "generated":
    raise SystemExit(report["error"])
"""
    cells = [
        {
            "cell_type": "markdown",
            "metadata": {},
            "source": (
                "# Candidate A ARC probe\n\n"
                "Five already-exposed training tasks. "
                "No test-solution file is loaded and no competition submission is written.\n\n"
                "The offline install and the two verified source patches run before the model load.\n"
            ),
        }
    ]
    for cell in qual["cells"][1:5]:
        cells.append(code(source_of(cell)))
    cells.append(code(arc.strip() + "\n"))
    for index, cell in enumerate(cells):
        if cell["cell_type"] == "code":
            compile(cell["source"], "cell%s" % index, "exec")
    notebook = {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 4,
    }
    path = HERE / "candidate-a-arc-probe.ipynb"
    path.write_text(json.dumps(notebook, indent=2, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    print("bytes", path.stat().st_size, "cells", len(cells))


if __name__ == "__main__":
    main()
