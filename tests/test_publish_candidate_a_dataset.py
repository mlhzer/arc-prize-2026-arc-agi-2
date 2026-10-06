"""Audit-mode tests for the Candidate A dataset publication script."""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCRIPT = ROOT / "kaggle" / "publish_candidate_a_dataset.ps1"
BUNDLE = ROOT / "kaggle" / "stage-a-candidate-a"
RECORD = ROOT / "docs" / "research" / "provenance" / "phase3-candidate-a-kaggle-publication.md"
EXECUTION_FILES = (
    "candidate-a-artifact.json",
    "candidate-a-profile.json",
    "compare_candidate_a_metadata.py",
    "hf_causal_lm_gpu_benchmark.py",
    "kernel-metadata.json",
    "stage_a.py",
    "verify_hf_model_package.py",
)
UPLOADABLE_FILES = (
    "candidate-a-artifact.json",
    "candidate-a-profile.json",
    "compare_candidate_a_metadata.py",
    "hf_causal_lm_gpu_benchmark.py",
    "stage_a.py",
    "verify_hf_model_package.py",
)
RECORDED_SHA256 = {
    "candidate-a-artifact.json": "faed9e991ed7d9c9a0b81b591975d40d6b9b3041bcd1ec19a6d48314f861754c",
    "candidate-a-profile.json": "0f508204937b6bac35c81f418475a8957c8aa210ce095ca723414db5e4e16e12",
    "compare_candidate_a_metadata.py": "e8c478d9558773e208e0e868a1e29ff2d5a95708523b6f373df563d8114c29dc",
    "hf_causal_lm_gpu_benchmark.py": "578a0970336d7ad313f2cc0615450a7d0950cf9f5e43e67dd2268d2cb02ebab2",
    "kernel-metadata.json": "aedd8295592fbc833e7f1d0cb7afc24b1a789689ea9b03292f3d5338a87e49d4",
    "stage_a.py": "89c1ef279c404d6b7b5a451ce56c654d1bb73584e6510d96beb21f60e3fb7eff",
    "verify_hf_model_package.py": "b80d51ee64be7de57c8ae8cb18bf1e4b14acb62b01d15a0a2a2f9b01676a3d52",
}


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def run_publish(repo_root: Path, staging_parent: Path, *extra: str) -> subprocess.CompletedProcess[str]:
    return subprocess.run(
        [
            "powershell",
            "-NoProfile",
            "-ExecutionPolicy",
            "Bypass",
            "-File",
            str(SCRIPT),
            "-RepoRoot",
            str(repo_root),
            "-StagingParent",
            str(staging_parent),
            *extra,
        ],
        check=False,
        capture_output=True,
        text=True,
    )


def make_fixture(root: Path, *, omit: str | None = None, extra: dict[str, str] | None = None) -> None:
    bundle = root / "kaggle" / "stage-a-candidate-a"
    bundle.mkdir(parents=True)
    for name in EXECUTION_FILES:
        if name == omit:
            continue
        shutil.copyfile(BUNDLE / name, bundle / name)
    for name, contents in (extra or {}).items():
        target = bundle / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_text(contents, encoding="utf-8")


class PublishCandidateADatasetTests(unittest.TestCase):
    def test_recorded_hashes_match_frozen_bundle(self) -> None:
        record = RECORD.read_text(encoding="utf-8")
        for name, digest in RECORDED_SHA256.items():
            self.assertEqual(sha256(BUNDLE / name), digest, name)
            self.assertIn(digest.upper(), record)

    def test_provenance_record_keeps_identity_boundaries(self) -> None:
        record = RECORD.read_text(encoding="utf-8")
        artifact = json.loads((BUNDLE / "candidate-a-artifact.json").read_text(encoding="utf-8"))
        profile = json.loads((BUNDLE / "candidate-a-profile.json").read_text(encoding="utf-8"))
        required = [
            "mlhzer/arc-prize-2026-arc-agi-2",
            "01c78dabf0443fed01ae94223e1aecd291d7d966",
            artifact["artifact_id"],
            artifact["upstream_revision"],
            artifact["artifact_manifest_sha256"],
            profile["profile_id"],
            "qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1",
            "/kaggle/input/models/qwen-lm/qwen2.5-coder/transformers/14b-instruct-awq/1",
            "1e7b464de6a968b8a865aca1b852f2b7619c921ecaa1b556160390cb57fe6a24",
            "The Kaggle-mounted version differs from the frozen offline Candidate A in three metadata/configuration files; the discrepancy was detected and characterized before execution.",
            "mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle",
            "dataset-metadata.json",
            "datasets-metadata.json",
            "MIT-0",
            "frozen Git source bundle",
            "Kaggle uploadable dataset payload",
            "Observed Kaggle dataset file inventory: six files.",
            "Kaggle status: ready.",
            "kernel push",
            "reserved Kaggle dataset-upload metadata",
            "mlhzer/arc-agi-2-stage-a-source-bundle-5893488",
            "Observed historical Kaggle file inventory: exactly 77 files.",
            "duplicated repository tree",
            "not the canonical execution dataset",
            "docs/audits/phase0-audit-result.md",
            "evidence/runs/phase2-sealed-v1/metrics.json",
            "configs/phase2-experiment.json",
            "kaggle/stage-a-candidate-a/kernel-metadata.json",
            "stage-a-candidate-a/kernel-metadata.json",
            "remains only in the frozen Git Stage-A bundle",
        ]
        for text in required:
            self.assertIn(text, record)
        self.assertEqual(len(UPLOADABLE_FILES), 6)
        for name in UPLOADABLE_FILES:
            self.assertIn(name, record)
        self.assertNotIn("dataset contains seven", record.lower())
        self.assertNotIn("seven-file kaggle dataset", record.lower())
        self.assertNotIn("dataset creation succeeded", record.lower())
        self.assertNotIn("stage-a success", record.lower())

    def test_historical_inventory_is_77_and_distinct(self) -> None:
        record = RECORD.read_text(encoding="utf-8")
        section = record.split("## J. Historical source dataset", 1)[1]
        additional = section.split("The eight additional paths are:", 1)[1].split(
            "Relative paths inside the duplicated repository tree:", 1
        )[0]
        relative = section.split("Relative paths inside the duplicated repository tree:", 1)[1].split("\n\n|", 1)[0]
        additional_paths = [line[2:].strip("`") for line in additional.splitlines() if line.startswith("- `")]
        relative_paths = [line[2:].strip("`") for line in relative.splitlines() if line.startswith("- `")]
        self.assertEqual(len(additional_paths), 8)
        self.assertEqual(len(relative_paths), 69)
        self.assertEqual(len(set(additional_paths + relative_paths)), 77)
        self.assertIn("kaggle/stage-a-candidate-a/kernel-metadata.json", relative_paths)
        self.assertIn("stage-a-candidate-a/kernel-metadata.json", additional_paths)
        self.assertNotIn("compare_candidate_a_metadata.py", relative_paths)
        self.assertIn("compare_candidate_a_metadata.py", additional_paths)
        self.assertIn("mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle", section)

    def test_audit_stages_exact_flat_bundle(self) -> None:
        before = {name: sha256(BUNDLE / name) for name in EXECUTION_FILES}
        with tempfile.TemporaryDirectory() as directory:
            staging_parent = Path(directory)
            result = run_publish(ROOT, staging_parent)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn("mode=audit", result.stdout)
            self.assertIn("source_bundle_files=7", result.stdout)
            self.assertIn("kaggle_uploadable_files=6", result.stdout)
            self.assertIn("reserved_kaggle_metadata_files=1", result.stdout)
            self.assertIn("reserved_kaggle_metadata=kernel-metadata.json", result.stdout)
            self.assertIn("kernel-metadata.json=reserved_kaggle_dataset_upload", result.stdout)
            self.assertIn("kaggle_uploadable_payload=" + ",".join(UPLOADABLE_FILES), result.stdout)
            self.assertNotIn("kaggle_uploadable_payload=kernel-metadata.json", result.stdout)
            staging = staging_parent / "arc-agi-2-candidate-a-stage-a-execution-bundle"
            entries = list(staging.iterdir())
            self.assertTrue(all(entry.is_file() for entry in entries))
            self.assertEqual(
                sorted(entry.name for entry in entries if entry.name != "dataset-metadata.json"),
                sorted(EXECUTION_FILES),
            )
            metadata = json.loads((staging / "dataset-metadata.json").read_text(encoding="utf-8"))
            self.assertEqual(metadata["title"], "ARC-AGI-2 | Candidate A Stage-A Execution Bundle")
            self.assertEqual(metadata["id"], "mlhzer/arc-agi-2-candidate-a-stage-a-execution-bundle")
            self.assertEqual(metadata["licenses"], [{"name": "other"}])
            self.assertIn("No model weights are included", metadata["description"])
            self.assertIn("MIT-0", metadata["description"])
            self.assertGreaterEqual(len(metadata["title"]), 6)
            self.assertLessEqual(len(metadata["title"]), 50)
            slug = metadata["id"].split("/", 1)[1]
            self.assertGreaterEqual(len(slug), 6)
            self.assertLessEqual(len(slug), 50)
            for name in EXECUTION_FILES:
                self.assertEqual(sha256(staging / name), before[name])
        self.assertEqual({name: sha256(BUNDLE / name) for name in EXECUTION_FILES}, before)

    def test_audit_rejects_missing_and_unexpected_files(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            missing_repo = root / "missing"
            make_fixture(missing_repo, omit="stage_a.py")
            missing = run_publish(missing_repo, root / "missing-stage")
            self.assertNotEqual(missing.returncode, 0)
            self.assertIn("missing source file: stage_a.py", missing.stderr)

            weight_repo = root / "weight"
            make_fixture(weight_repo, extra={"model.safetensors": "not a weight"})
            weight = run_publish(weight_repo, root / "weight-stage")
            self.assertNotEqual(weight.returncode, 0)
            self.assertIn("unexpected file in source bundle: model.safetensors", weight.stderr)

            reserved_repo = root / "reserved"
            make_fixture(reserved_repo, omit="kernel-metadata.json")
            reserved = run_publish(reserved_repo, root / "reserved-stage")
            self.assertNotEqual(reserved.returncode, 0)
            self.assertIn("missing source file: kernel-metadata.json", reserved.stderr)

    def test_audit_excludes_bytecode(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repo = root / "repo"
            make_fixture(
                repo,
                extra={
                    "__pycache__/stage_a.cpython-312.pyc": "bytecode",
                    "ignored.pyc": "bytecode",
                },
            )
            result = run_publish(repo, root / "stage")
            self.assertEqual(result.returncode, 0, result.stderr)
            staged = set((root / "stage" / "arc-agi-2-candidate-a-stage-a-execution-bundle").iterdir())
            self.assertFalse(any(path.name == "__pycache__" or path.name.endswith(".pyc") for path in staged))

    def test_create_switch_uses_private_flat_command(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            repo = root / "repo"
            make_fixture(repo)
            log = root / "invoke.txt"
            stub = root / "kaggle-stub.cmd"
            stub.write_text(f'@echo off\r\necho %*> "{log}"\r\nexit /b 0\r\n', encoding="ascii")
            result = run_publish(
                repo,
                root / "stage",
                "-Create",
                "-KaggleExecutable",
                str(stub),
            )
            self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
            self.assertIn("mode=create", result.stdout)
            command = log.read_text(encoding="utf-8")
            self.assertIn("datasets create -p", command)
            self.assertNotIn("--public", command)
            self.assertNotIn("--dir-mode", command)
            self.assertNotIn(" zip", command)
            self.assertNotIn(" tar", command)
