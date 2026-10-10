"""Build the qualification notebook. This file is not uploaded to Kaggle."""

from __future__ import annotations

import json
import shutil
from pathlib import Path


ROOT = Path(__file__).resolve().parents[3]
HERE = Path(__file__).resolve().parent
RECORDS = Path(r"C:\dev\arc-prize-2026\_records\kaggle\provenance-recovery-2026-10-10")


def code(source: str) -> dict:
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": source.strip("\n") + "\n",
    }


def markdown(source: str) -> dict:
    return {"cell_type": "markdown", "metadata": {}, "source": source.strip("\n") + "\n"}


CELLS = [
    markdown(
        """# Candidate A Stage-A Qualification

This notebook is a new offline qualification. It does not update `mlhzer/arc-prize-2026-arc-agi-2-solver` and it does not write a competition submission.

The October 8 notebook output is historical evidence only. This run is qualified only if the mounted files match the recorded hashes, the `gptqmodel/utils/hub.py` patch reproduces `dac77da9a199f5b09ed35f400c50dc0ff03fd2259e4df9b43b00e086a85406eb`, the model object loads, and a deterministic generation completes.

Dataset slugs are requested at version 1 in the kernel metadata. A slug in metadata is not, by itself, proof of the resolved mount version. The hardware section records the observed GPU count rather than treating `NvidiaL4` as that count.
"""
    ),
    code(
        r"""
import hashlib
import json
import os
import subprocess
from pathlib import Path

BASE_COMMIT = "ce698397a20b020df5a1db5db0db56b9622417d1"
WORKING = Path("/kaggle/working")
MANIFEST_PATH = WORKING / "candidate_a_qualification_manifest.json"
EXPECTED_SHA256 = {
    "candidate-a-artifact.json": "faed9e991ed7d9c9a0b81b591975d40d6b9b3041bcd1ec19a6d48314f861754c",
    "candidate-a-profile.json": "0f508204937b6bac35c81f418475a8957c8aa210ce095ca723414db5e4e16e12",
    "candidate_a_environment_qualification.py": "5e1553f6449c45a1ef0b11654db5b46f1bdb84750a55f463fb27ee6324259219",
    "compare_candidate_a_metadata.py": "e8c478d9558773e208e0e868a1e29ff2d5a95708523b6f373df563d8114c29dc",
    "defuser-0.0.28.offline": "e8cd3805dc9189a0ea8151b17eea9b8bc2223861b26687f85da7ed00803b7c40",
    "device_smi-0.5.7.offline": "0e46ce3379e5e879d6a04b9266b9896cbbbfae3d62b22bba2ae2c9299b5a6469",
    "gptqmodel-6.0.3cu128torch2.11-cp313-cp313-linux_x86_64.offline": "cd52616d03a3cc83cb5cf3e081ee958598493195240c853ec428b60debed1d23",
    "hf_causal_lm_gpu_benchmark.py": "578a0970336d7ad313f2cc0615450a7d0950cf9f5e43e67dd2268d2cb02ebab2",
    "install_candidate_a_gptqmodel_offline.py": "44ed4619e9a2347d04f387efe7f40ab858eae225e571a25c4191e803f3d72b7e",
    "logbar-0.4.14.offline": "4ab9ad3896a297562937187204f5a84e81b869039848dd5ea19b1ad966fdf3fc",
    "pypcre-0.6.2.offline": "c6925d4a0af2fa27a24656bf02cac4d75e0a00fdf2c70a1b8d4cc99c32d0c57c",
    "stage_a.py": "89c1ef279c404d6b7b5a451ce56c654d1bb73584e6510d96beb21f60e3fb7eff",
    "tokenicer-0.0.14.offline": "ef4d8346e1cc747f2c7854eb6510b6fe95d09941ed33b4a89ea1f1bbb7b849d0",
    "verify_hf_model_package.py": "b80d51ee64be7de57c8ae8cb18bf1e4b14acb62b01d15a0a2a2f9b01676a3d52",
}
NEEDLES = {
    "execution_bundle": "stage_a.py",
    "offline_dependencies": "gptqmodel-6.0.3cu128torch2.11-cp313-cp313-linux_x86_64.offline",
    "runtime_scripts": "candidate_a_environment_qualification.py",
}


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(8 * 1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def command_text(args: list[str]) -> dict:
    result = subprocess.run(args, capture_output=True, text=True)
    return {
        "args": args,
        "returncode": result.returncode,
        "stderr": result.stderr,
        "stdout": result.stdout,
    }


hardware = {
    "nvidia_smi_l": command_text(["nvidia-smi", "-L"]),
    "nvidia_smi_query": command_text(
        [
            "nvidia-smi",
            "--query-gpu=index,name,uuid,memory.total,memory.used",
            "--format=csv,noheader",
        ]
    ),
}
try:
    import torch

    hardware["torch_version"] = torch.__version__
    hardware["torch_cuda_available"] = bool(torch.cuda.is_available())
    hardware["torch_cuda_device_count"] = int(torch.cuda.device_count())
    hardware["torch_devices"] = []
    for index in range(torch.cuda.device_count()):
        props = torch.cuda.get_device_properties(index)
        hardware["torch_devices"].append(
            {
                "index": index,
                "name": props.name,
                "total_memory_bytes": int(props.total_memory),
                "uuid": str(getattr(props, "uuid", "")),
            }
        )
except Exception as exc:
    hardware["torch_inspection_error"] = f"{type(exc).__name__}: {exc}"

mounts = {key: [] for key in NEEDLES}
root = Path("/kaggle/input")
if root.is_dir():
    for current, dirnames, filenames in os.walk(root, followlinks=False):
        names = set(filenames)
        for key, needle in NEEDLES.items():
            if needle in names:
                mounts[key].append(current)
        dirnames[:] = [name for name in dirnames if name != "__pycache__"]

rows = []
for role, directories in mounts.items():
    for directory in directories:
        for path in sorted(Path(directory).iterdir()):
            if not path.is_file():
                continue
            digest = sha256_file(path)
            expected = EXPECTED_SHA256.get(path.name)
            rows.append(
                {
                    "expected_sha256": expected,
                    "matches_expected": None if expected is None else digest == expected,
                    "name": path.name,
                    "path": str(path),
                    "role": role,
                    "sha256": digest,
                    "size_bytes": path.stat().st_size,
                }
            )

manifest = {
    "base_commit": BASE_COMMIT,
    "dataset_version_pin_note": (
        "Kernel metadata requests each dataset slug with /1. "
        "The resolved mount paths are recorded here. A path without a version "
        "component does not independently prove that pin."
    ),
    "dataset_version_pin_requested": {
        "mlhzer/arc-agi-2-candidate-a-runtime-scripts": 1,
        "mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle": 1,
        "mlhzer/arc-candidate-a-offline-dependencies": 1,
    },
    "hardware": hardware,
    "kernel_slug": "mlhzer/candidate-a-stage-a-qualification",
    "model_source_requested": "qwen-lm/qwen2.5-coder/Transformers/14b-instruct-awq/1",
    "mounted_files": rows,
    "mounts": mounts,
    "stage": "hardware_and_mounts",
}
MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(json.dumps({"hardware": hardware, "mounts": mounts}, indent=2, sort_keys=True))
mismatches = [row for row in rows if row["matches_expected"] is False]
if any(len(directories) != 1 for directories in mounts.values()) or mismatches:
    raise SystemExit(f"mount or hash gate failed: mismatches={len(mismatches)}")
"""
    ),
    code(
        r"""
import json
import subprocess
import sys
from pathlib import Path

manifest_path = Path("/kaggle/working/candidate_a_qualification_manifest.json")
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
scripts = Path(manifest["mounts"]["runtime_scripts"][0])
dependencies = Path(manifest["mounts"]["offline_dependencies"][0])
report = Path("/kaggle/working/candidate_a_gptqmodel_install_report.json")
result = subprocess.run(
    [
        sys.executable,
        str(scripts / "install_candidate_a_gptqmodel_offline.py"),
        "--dependency-dir",
        str(dependencies),
        "--report",
        str(report),
    ],
    text=True,
)
report_body = json.loads(report.read_text(encoding="utf-8")) if report.is_file() else {}
installation = report_body.get("installation_result") if isinstance(report_body.get("installation_result"), dict) else {}
imports = report_body.get("imports") if isinstance(report_body.get("imports"), list) else []
gptq_errors = [
    item.get("error")
    for item in imports
    if isinstance(item, dict) and item.get("module") == "gptqmodel" and not item.get("imported")
]
other_import_failures = [
    item for item in imports if isinstance(item, dict) and item.get("module") != "gptqmodel" and not item.get("imported")
]
expected_pre_patch = gptq_errors == ["AttributeError: module 'transformers.utils.hub' has no attribute 'create_repo'"]
manifest["installer_returncode"] = result.returncode
manifest["installer_status"] = installation.get("status")
manifest["installer_pre_patch_gptqmodel_error"] = gptq_errors
manifest["stage"] = "installer"
manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("installer_returncode", result.returncode)
print("installer_status", installation.get("status"))
print("pre_patch_gptqmodel_error", gptq_errors)
if installation.get("status") != "installed" or other_import_failures or not expected_pre_patch:
    raise SystemExit("offline installer did not reach the expected pre-patch state; model load was not started")
"""
    ),
    code(
        r"""
import hashlib
import json
from pathlib import Path

EXPECTED_ORIGINAL = "bd02396b9624edbb14217ede4a2de2fc9a79b89c4c649d84634474cfde5f521c"
EXPECTED_PATCHED = "dac77da9a199f5b09ed35f400c50dc0ff03fd2259e4df9b43b00e086a85406eb"
hub_file = Path("/usr/local/lib/python3.13/dist-packages/gptqmodel/utils/hub.py")
backup_file = Path("/kaggle/working/gptqmodel_hub.py.pre_compat_patch")
patched_copy = Path("/kaggle/working/gptqmodel_utils_hub.patched.py")
manifest_path = Path("/kaggle/working/candidate_a_qualification_manifest.json")
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))

if not hub_file.is_file():
    raise FileNotFoundError(hub_file)
original = hub_file.read_bytes()
original_sha256 = hashlib.sha256(original).hexdigest()
backup_file.write_bytes(original)
if backup_file.read_bytes() != original:
    raise RuntimeError("Backup verification failed.")
if original_sha256 != EXPECTED_ORIGINAL:
    manifest["patch"] = {
        "original_bytes": len(original),
        "original_sha256": original_sha256,
        "status": "original_mismatch",
    }
    manifest["stage"] = "patch_stopped"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    raise SystemExit("installed hub.py does not match the recorded original; model load was not started")

text = original.decode("utf-8")
old_import = (
    "from transformers.utils import hub as transformers_hub\n"
    "from transformers.utils import logging as transformers_logging\n"
)
new_import = (
    "from transformers.utils import hub as transformers_hub\n"
    "from transformers.utils import logging as transformers_logging\n"
    "from huggingface_hub import create_repo, list_repo_tree\n"
)
old_assignments = (
    "cached_file = transformers_hub.cached_file\n"
    "create_repo = transformers_hub.create_repo\n"
    "has_file = transformers_hub.has_file\n"
    "hf_hub_download = transformers_hub.hf_hub_download\n"
    "list_repo_tree = transformers_hub.list_repo_tree\n"
    "snapshot_download = transformers_hub.snapshot_download\n"
)
new_assignments = (
    "cached_file = transformers_hub.cached_file\n"
    "has_file = transformers_hub.has_file\n"
    "hf_hub_download = transformers_hub.hf_hub_download\n"
    "snapshot_download = transformers_hub.snapshot_download\n"
)
if text.count(old_import) != 1 or text.count(old_assignments) != 1:
    raise RuntimeError("patch anchors were not unique")
patched = text.replace(old_import, new_import, 1)
patched = patched.replace(old_assignments, new_assignments, 1)
if patched == text:
    raise RuntimeError("Patch produced no change.")
hub_file.write_text(patched, encoding="utf-8", newline="")
patched_bytes = hub_file.read_bytes()
patched_copy.write_bytes(patched_bytes)
patched_sha256 = hashlib.sha256(patched_bytes).hexdigest()
verify = hub_file.read_text(encoding="utf-8")
if "from huggingface_hub import create_repo, list_repo_tree" not in verify:
    raise RuntimeError("New huggingface_hub import is missing.")
if "create_repo = transformers_hub.create_repo" in verify:
    raise RuntimeError("Old create_repo assignment still exists.")
if "list_repo_tree = transformers_hub.list_repo_tree" in verify:
    raise RuntimeError("Old list_repo_tree assignment still exists.")
manifest["patch"] = {
    "original_bytes": len(original),
    "original_sha256": original_sha256,
    "patched_bytes": len(patched_bytes),
    "patched_copy": str(patched_copy),
    "patched_sha256": patched_sha256,
    "status": "matched" if patched_sha256 == EXPECTED_PATCHED else "patched_mismatch",
}
manifest["stage"] = "patch"
manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print(json.dumps(manifest["patch"], indent=2, sort_keys=True))
if patched_sha256 != EXPECTED_PATCHED:
    raise SystemExit("patched hub.py hash does not match the recorded hash; model load was not started")
"""
    ),
    code(
        r"""
import json
import subprocess
import sys
from pathlib import Path

manifest_path = Path("/kaggle/working/candidate_a_qualification_manifest.json")
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
scripts = Path(manifest["mounts"]["runtime_scripts"][0])
diagnostic = scripts / "candidate_a_environment_qualification.py"
result = subprocess.run([sys.executable, str(diagnostic), "--input-root", "/kaggle/input"], text=True)
manifest["diagnostic_returncode"] = result.returncode
manifest["stage"] = "diagnostic"
outputs = {}
for name in (
    "candidate_a_environment_qualification.json",
    "candidate_a_environment_qualification.md",
    "candidate_a_runtime_metadata_observation.json",
    "candidate_a_gptqmodel_install_report.json",
    "gptqmodel_utils_hub.patched.py",
    "gptqmodel_hub.py.pre_compat_patch",
    "candidate_a_qualification_manifest.json",
):
    path = Path("/kaggle/working") / name
    if path.is_file():
        digest = __import__("hashlib").sha256(path.read_bytes()).hexdigest()
        outputs[name] = {"sha256": digest, "size_bytes": path.stat().st_size}
manifest["output_files"] = outputs
if (Path("/kaggle/working") / "candidate_a_environment_qualification.json").is_file():
    report = json.loads(
        (Path("/kaggle/working") / "candidate_a_environment_qualification.json").read_text(encoding="utf-8")
    )
    manifest["diagnostic_classification"] = report.get("classification")
    generation = report.get("generation") if isinstance(report.get("generation"), dict) else {}
    model_load = report.get("model_load") if isinstance(report.get("model_load"), dict) else {}
    manifest["model_load_succeeded"] = model_load.get("succeeded")
    manifest["generation_succeeded"] = generation.get("succeeded")
    manifest["generation_seconds"] = generation.get("generation_seconds")
    manifest["decoded_output"] = generation.get("decoded_output")
manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n", encoding="utf-8")
print("diagnostic_returncode", result.returncode)
print("classification", manifest.get("diagnostic_classification"))
if result.returncode != 0:
    raise SystemExit(result.returncode)
"""
    ),
]


def meta_patch_cell() -> dict:
    sys_path = str(ROOT / "kaggle" / "qualification")
    import sys
    sys.path.insert(0, sys_path)
    import patch_exllamav3_meta as patch

    source = f"""
import hashlib
import json
from pathlib import Path
import patch_marker

ORIGINAL_SHA256 = {patch.ORIGINAL_SHA256!r}
OLD_FUNCTION = {patch.OLD_FUNCTION!r}
NEW_FUNCTION = {patch.NEW_FUNCTION!r}
OLD_IMPORT = {patch.OLD_IMPORT!r}
NEW_IMPORT = {patch.NEW_IMPORT!r}

def locate_module() -> Path:
    import gptqmodel
    root = Path(gptqmodel.__file__).resolve().parent
    path = root / "nn_modules" / "exllamav3_torch.py"
    if not path.is_file():
        raise FileNotFoundError(path)
    return path

path = locate_module()
original = path.read_bytes()
original_sha256 = hashlib.sha256(original).hexdigest()
manifest_path = Path("/kaggle/working/candidate_a_qualification_manifest.json")
manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
if original_sha256 != ORIGINAL_SHA256:
    manifest["exllamav3_meta_patch"] = {{
        "original_sha256": original_sha256,
        "path": str(path),
        "status": "original_mismatch",
    }}
    manifest["stage"] = "exllamav3_patch_stopped"
    manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
    raise SystemExit("installed exllamav3_torch.py does not match GPTQModel 6.0.3; model load was not started")
text = original.decode("utf-8")
if text.count(OLD_FUNCTION) != 1 or text.count(OLD_IMPORT) != 1 or "import struct\\n" in text:
    raise RuntimeError("exllamav3_torch.py anchors were not unique")
patched = text.replace(OLD_IMPORT, NEW_IMPORT, 1).replace(OLD_FUNCTION, NEW_FUNCTION, 1)
path.write_text(patched, encoding="utf-8", newline="")
patched_bytes = path.read_bytes()
patched_sha256 = hashlib.sha256(patched_bytes).hexdigest()
backup = Path("/kaggle/working/exllamav3_torch.py.pre_meta_patch")
patched_copy = Path("/kaggle/working/exllamav3_torch.py.meta_patched")
backup.write_bytes(original)
patched_copy.write_bytes(patched_bytes)
manifest["exllamav3_meta_patch"] = {{
    "original_bytes": len(original),
    "original_sha256": original_sha256,
    "patched_bytes": len(patched_bytes),
    "patched_sha256": patched_sha256,
    "path": str(path),
    "status": "patched",
    "upstream": "GPTQModel v7.0.0 pull request 2825; same function body in v7.5.0",
}}
manifest["stage"] = "exllamav3_patch"
manifest_path.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\\n", encoding="utf-8")
print(json.dumps(manifest["exllamav3_meta_patch"], indent=2, sort_keys=True))
"""
    return code(source.replace("import patch_marker\n", ""))


def main() -> None:
    CELLS.insert(-1, meta_patch_cell())
    hub = ROOT / "kaggle" / "qualification" / "hub"
    hub.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(RECORDS / "hub-original.py", hub / "gptqmodel_utils_hub.py.original")
    shutil.copyfile(RECORDS / "hub-patched.py", hub / "gptqmodel_utils_hub.py.patched")
    notebook = {
        "cells": CELLS,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python"},
        },
        "nbformat": 4,
        "nbformat_minor": 4,
    }
    (HERE / "candidate-a-stage-a-qualification.ipynb").write_text(
        json.dumps(notebook, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
        newline="\n",
    )
    print("notebook", (HERE / "candidate-a-stage-a-qualification.ipynb").stat().st_size)


if __name__ == "__main__":
    main()
