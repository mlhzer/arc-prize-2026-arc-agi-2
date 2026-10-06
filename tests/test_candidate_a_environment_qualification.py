"""Offline tests for the Candidate A environment qualification helpers."""

from __future__ import annotations

import importlib.util
import json
import shutil
import unittest
from pathlib import Path
from unittest import mock


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "kaggle" / "diagnostics" / "candidate_a_environment_qualification.py"
BUNDLE = ROOT / "kaggle" / "stage-a-candidate-a"


def load_module():
    spec = importlib.util.spec_from_file_location("candidate_a_environment_qualification", MODULE_PATH)
    if spec is None or spec.loader is None:
        raise RuntimeError("could not load qualification diagnostic")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


MODULE = load_module()


def write_dataset(directory: Path) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    for name in MODULE.DATASET_FILES:
        shutil.copyfile(BUNDLE / name, directory / name)


def write_model(directory: Path, *, model_type: str = "qwen2", bits: int = 4) -> None:
    directory.mkdir(parents=True, exist_ok=True)
    config = {
        "architectures": ["Qwen2ForCausalLM"],
        "model_type": model_type,
        "quantization_config": {
            "bits": bits,
            "group_size": 128,
            "quant_method": "awq",
            "version": "gemm",
            "zero_point": True,
        },
    }
    (directory / "config.json").write_text(json.dumps(config), encoding="utf-8")
    for name in ("generation_config.json", "tokenizer_config.json", "tokenizer.json"):
        (directory / name).write_text("{}", encoding="utf-8")
    (directory / "vocab.json").write_text("{}", encoding="utf-8")
    (directory / "merges.txt").write_text("a b\n", encoding="utf-8")
    (directory / "model-00001-of-00001.safetensors").write_bytes(b"shard")
    index = {"weight_map": {"weight": "model-00001-of-00001.safetensors"}}
    (directory / "model.safetensors.index.json").write_text(json.dumps(index), encoding="utf-8")


def execution_state(**overrides: object) -> dict:
    state = {
        "dataset": "selected",
        "generation_ok": True,
        "gpu_placement_ok": True,
        "identity": "EXACT_MATCH",
        "model": "selected",
        "model_loaded": True,
        "quantization_ok": True,
        "tokenizer_loaded": True,
    }
    state.update(overrides)
    return state


class QualificationHelperTests(unittest.TestCase):
    def test_published_dataset_hashes_match_frozen_bundle_files(self) -> None:
        for name, digest in MODULE.DATASET_FILE_SHA256.items():
            self.assertEqual(MODULE.sha256_file(BUNDLE / name), digest, name)
        self.assertNotIn("kernel-metadata.json", MODULE.DATASET_FILES)

    def test_exact_six_file_root_is_selected_without_kernel_metadata(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            dataset = root / "mounted-dataset"
            write_dataset(dataset)
            discovered = MODULE.discover_datasets(root)
            choice = MODULE.select_dataset(discovered)
            self.assertEqual(choice["status"], "selected")
            self.assertEqual(Path(choice["path"]), dataset)
            self.assertEqual(discovered["exact_roots"][0]["unexpected_files"], [])
            self.assertFalse(discovered["exact_roots"][0]["nested_directories_present"])
            report = MODULE.dataset_file_report(dataset)
            self.assertTrue(all(item["sha256_matches_published_bundle"] for item in report))

    def test_kernel_metadata_and_historical_bundle_are_not_selected(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            bundled = MODULE.discover_datasets(BUNDLE)
            self.assertEqual(bundled["exact_roots"], [])
            self.assertTrue(bundled["rejected_not_flat"])
            historical = root / "arc-agi-2-stage-a-source-bundle-5893488" / "stage-a-candidate-a"
            clean = root / "candidate-execution"
            write_dataset(historical)
            write_dataset(clean)
            discovered = MODULE.discover_datasets(root)
            choice = MODULE.select_dataset(discovered)
            self.assertEqual(choice["status"], "selected")
            self.assertEqual(Path(choice["path"]), clean)
            self.assertTrue(discovered["rejected_historical"])
            self.assertTrue(discovered["historical_mounts"])

    def test_ambiguous_dataset_roots_stop_selection(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_dataset(root / "one")
            write_dataset(root / "two")
            choice = MODULE.select_dataset(MODULE.discover_datasets(root))
            self.assertEqual(choice["status"], "ambiguous")
            self.assertEqual(len(choice["paths"]), 2)

    def test_model_root_requires_load_bearing_identity(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            config_only = root / "config-only"
            config_only.mkdir()
            (config_only / "config.json").write_text('{"model_type":"qwen2"}', encoding="utf-8")
            wrong = root / "wrong-quant"
            write_model(wrong, bits=8)
            good = root / "candidate"
            write_model(good)
            self.assertIsNone(MODULE.assess_model_directory(config_only))
            self.assertFalse(MODULE.assess_model_directory(wrong)["accepted"])
            self.assertTrue(MODULE.assess_model_directory(good)["accepted"])
            discovered = MODULE.discover_models(root)
            choice = MODULE.select_model(discovered)
            self.assertEqual(choice["status"], "selected")
            self.assertEqual(Path(choice["path"]), good)

    def test_ambiguous_model_roots(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            write_model(root / "a")
            write_model(root / "b")
            choice = MODULE.select_model(MODULE.discover_models(root))
            self.assertEqual(choice["status"], "ambiguous")

    def test_sha256_and_identity_classification(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory)
            write_model(model)
            config_hash = MODULE.sha256_file(model / "config.json")
            self.assertEqual(config_hash, MODULE.sha256_bytes((model / "config.json").read_bytes()))
            exact = MODULE.compare_portable_files(model, {"config.json": config_hash})
            self.assertEqual(exact["identity"], "EXACT_MATCH")
            known = MODULE.compare_portable_files(model, {"config.json": "0" * 64})
            self.assertEqual(known["identity"], "KNOWN_METADATA_DISCREPANCY")
            self.assertFalse(known["files"][0]["matches_previously_observed_sha256"])
            unexpected = MODULE.compare_portable_files(model, {"merges.txt": "0" * 64})
            self.assertEqual(unexpected["identity"], "UNEXPECTED_LOAD_BEARING_MISMATCH")
            missing = MODULE.compare_portable_files(model, {"missing.bin": "0" * 64})
            self.assertEqual(missing["identity"], "MISSING_REQUIRED_FILE")

    def test_runtime_observation_rejects_tampered_sha(self) -> None:
        import sys
        import tempfile

        sys.path.insert(0, str(BUNDLE))
        from compare_candidate_a_metadata import emit_observation

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            model = root / "model"
            model.mkdir()
            for name in MODULE.KNOWN_METADATA_FILES:
                (model / name).write_text('{"transformers_version":"4.43.1"}\n', encoding="utf-8")
            observation = root / "observation.json"
            payload = emit_observation(model, "resource", observation, None)
            self.assertEqual(MODULE.validate_runtime_observation(payload), [])
            payload["files"]["config.json"]["sha256"] = "0" * 64
            self.assertTrue(MODULE.validate_runtime_observation(payload))

    def test_frozen_compare_module_hash_gate(self) -> None:
        module = MODULE.load_frozen_compare_module(BUNDLE / "compare_candidate_a_metadata.py")
        self.assertEqual(module.METADATA_FILES, MODULE.KNOWN_METADATA_FILES)

    def test_environment_filter_drops_secrets(self) -> None:
        with mock.patch.object(MODULE, "ENVIRONMENT_ALLOWLIST", ("HF_TOKEN", "HF_HUB_OFFLINE", "CUDA_VISIBLE_DEVICES")):
            selected = MODULE.relevant_environment(
                {
                    "API_TOKEN": "secret",
                    "CUDA_VISIBLE_DEVICES": "0",
                    "HF_HUB_OFFLINE": "1",
                    "HF_TOKEN": "secret",
                    "KAGGLE_KEY": "secret",
                }
            )
        self.assertEqual(selected, {"CUDA_VISIBLE_DEVICES": "0", "HF_HUB_OFFLINE": "1"})

    def test_classification_matrix(self) -> None:
        self.assertEqual(MODULE.qualification_classification(execution_state()), "PASS")
        known = execution_state(identity="KNOWN_METADATA_DISCREPANCY")
        self.assertEqual(MODULE.qualification_classification(known), "PASS_WITH_KNOWN_METADATA_DISCREPANCY")
        self.assertIn("not classified as corruption", MODULE.classification_reason("PASS_WITH_KNOWN_METADATA_DISCREPANCY", None))
        self.assertEqual(MODULE.qualification_classification(execution_state(dataset="ambiguous")), "FAIL")
        self.assertEqual(MODULE.qualification_classification(execution_state(model="missing")), "FAIL")
        self.assertEqual(
            MODULE.qualification_classification(execution_state(identity="UNEXPECTED_LOAD_BEARING_MISMATCH")),
            "FAIL",
        )
        self.assertEqual(MODULE.qualification_classification(execution_state(tokenizer_loaded=False)), "FAIL")
        self.assertEqual(MODULE.qualification_classification(execution_state(identity="INSUFFICIENT_EVIDENCE")), "INCONCLUSIVE")
        self.assertEqual(MODULE.qualification_classification(execution_state(generation_ok=None)), "INCONCLUSIVE")

    def test_markdown_includes_stop_instruction(self) -> None:
        report = {
            "classification": "INCONCLUSIVE",
            "classification_reason": "Not run.",
            "dataset": {},
            "metadata_comparison": {},
            "model": {},
        }
        rendered = MODULE.render_markdown(report)
        self.assertIn(MODULE.STOP_INSTRUCTION, rendered)
        self.assertIn("INCONCLUSIVE", rendered)


if __name__ == "__main__":
    unittest.main()
