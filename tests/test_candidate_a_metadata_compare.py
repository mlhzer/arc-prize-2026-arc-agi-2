"""Offline tests for the Candidate A metadata diagnostic."""

from __future__ import annotations

import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "kaggle" / "stage-a-candidate-a"))

from compare_candidate_a_metadata import compare, emit_observation, load_profile


PROFILE = {
    "context_limit": 32768,
    "eos_policy": "preserve_generation_config_eos_list_do_not_replace_with_single_tokenizer_eos",
    "generation": {"do_sample": False, "num_beams": 1, "use_cache": True},
    "max_new_tokens": 120,
}


def _tree(root: Path, config: dict, generation: dict, tokenizer: dict) -> None:
    root.mkdir(parents=True, exist_ok=True)
    (root / "config.json").write_text(json.dumps(config), encoding="utf-8")
    (root / "generation_config.json").write_text(json.dumps(generation), encoding="utf-8")
    (root / "tokenizer_config.json").write_text(json.dumps(tokenizer), encoding="utf-8")


BASE_CONFIG = {
    "architectures": ["Qwen2ForCausalLM"],
    "hidden_size": 5120,
    "model_type": "qwen2",
    "num_hidden_layers": 48,
    "quantization_config": {"bits": 4, "quant_method": "awq"},
    "transformers_version": "4.43.1",
    "vocab_size": 152064,
}
BASE_GENERATION = {
    "do_sample": True,
    "eos_token_id": [151645, 151643],
    "repetition_penalty": 1.05,
    "temperature": 0.7,
    "transformers_version": "4.43.1",
}
BASE_TOKENIZER = {
    "chat_template": "template",
    "eos_token": "<|im_end|>",
    "model_max_length": 32768,
    "tokenizer_class": "Qwen2Tokenizer",
}


class CompareTests(unittest.TestCase):
    def _pair(self, mutate) -> dict:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            offline = root / "offline"
            kaggle = root / "kaggle"
            _tree(offline, BASE_CONFIG, BASE_GENERATION, BASE_TOKENIZER)
            config = json.loads(json.dumps(BASE_CONFIG))
            generation = json.loads(json.dumps(BASE_GENERATION))
            tokenizer = json.loads(json.dumps(BASE_TOKENIZER))
            mutate(config, generation, tokenizer)
            _tree(kaggle, config, generation, tokenizer)
            from compare_candidate_a_metadata import read_directory_files

            return compare(read_directory_files(offline), read_directory_files(kaggle), PROFILE)

    def test_identical_json_is_byte_identical(self) -> None:
        report = self._pair(lambda config, generation, tokenizer: None)
        self.assertEqual(report["disposition"], "BYTE_IDENTICAL")

    def test_reordered_keys_are_canonical_equal(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            offline = root / "offline"
            kaggle = root / "kaggle"
            offline.mkdir()
            kaggle.mkdir()
            (offline / "config.json").write_text('{"a": 1, "b": 2}\n', encoding="utf-8")
            (kaggle / "config.json").write_text('{"b": 2, "a": 1}\n', encoding="utf-8")
            (offline / "generation_config.json").write_text("{}\n", encoding="utf-8")
            (kaggle / "generation_config.json").write_text("{}\n", encoding="utf-8")
            (offline / "tokenizer_config.json").write_text("{}\n", encoding="utf-8")
            (kaggle / "tokenizer_config.json").write_text("{}\n", encoding="utf-8")
            from compare_candidate_a_metadata import read_directory_files

            report = compare(read_directory_files(offline), read_directory_files(kaggle), PROFILE)
        self.assertFalse(report["files"][0]["byte_equal"])
        self.assertTrue(report["files"][0]["canonical_json_equal"])
        self.assertEqual(
            report["disposition"],
            "SEMANTICALLY_EQUIVALENT_FOR_STAGE_A_PENDING_RUNTIME_CONFIRMATION",
        )

    def test_version_metadata_only(self) -> None:
        report = self._pair(lambda config, generation, tokenizer: config.update(transformers_version="4.41.1"))
        self.assertEqual(report["disposition"], "SEMANTICALLY_EQUIVALENT_FOR_STAGE_A_PENDING_RUNTIME_CONFIRMATION")
        self.assertEqual(report["files"][0]["diffs"][0]["classification"], "VERSION_METADATA")

    def test_generation_temperature_is_overridden(self) -> None:
        report = self._pair(lambda config, generation, tokenizer: generation.update(temperature=0.2))
        diff = report["files"][1]["diffs"][0]
        self.assertEqual(diff["classification"], "GENERATION_BEHAVIOR")
        self.assertIn("overridden by frozen Stage-A profile", diff["stage_a_relevance"])
        self.assertEqual(
            report["disposition"],
            "SEMANTICALLY_EQUIVALENT_FOR_STAGE_A_PENDING_RUNTIME_CONFIRMATION",
        )

    def test_repetition_penalty_is_not_overridden(self) -> None:
        report = self._pair(lambda config, generation, tokenizer: generation.update(repetition_penalty=1.2))
        self.assertEqual(report["disposition"], "MATERIAL_DIFFERENCE_REQUIRES_REVIEW")
        self.assertIn("repetition_penalty", report["files"][1]["diffs"][0]["stage_a_relevance"])

    def test_architecture_difference_requires_review(self) -> None:
        report = self._pair(lambda config, generation, tokenizer: config.update(num_hidden_layers=32))
        self.assertEqual(report["disposition"], "MATERIAL_DIFFERENCE_REQUIRES_REVIEW")
        self.assertEqual(report["files"][0]["diffs"][0]["classification"], "ARCHITECTURE")

    def test_quantization_difference_requires_review(self) -> None:
        report = self._pair(
            lambda config, generation, tokenizer: config["quantization_config"].update(quant_method="gptq")
        )
        self.assertEqual(report["disposition"], "MATERIAL_DIFFERENCE_REQUIRES_REVIEW")
        self.assertEqual(report["files"][0]["diffs"][0]["classification"], "QUANTIZATION")

    def test_tokenizer_special_token_difference_requires_review(self) -> None:
        report = self._pair(lambda config, generation, tokenizer: tokenizer.update(eos_token="<|end|>"))
        self.assertEqual(report["disposition"], "MATERIAL_DIFFERENCE_REQUIRES_REVIEW")
        self.assertEqual(report["files"][2]["diffs"][0]["classification"], "TOKENIZATION")

    def test_unknown_field_requires_review(self) -> None:
        report = self._pair(lambda config, generation, tokenizer: config.update(unexpected_flag=True))
        self.assertEqual(report["files"][0]["diffs"][0]["classification"], "UNKNOWN_REQUIRES_REVIEW")
        self.assertEqual(report["disposition"], "MATERIAL_DIFFERENCE_REQUIRES_REVIEW")

    def test_malformed_json_is_insufficient(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            offline = root / "offline"
            kaggle = root / "kaggle"
            _tree(offline, BASE_CONFIG, BASE_GENERATION, BASE_TOKENIZER)
            _tree(kaggle, BASE_CONFIG, BASE_GENERATION, BASE_TOKENIZER)
            (kaggle / "config.json").write_text("{", encoding="utf-8")
            from compare_candidate_a_metadata import read_directory_files

            report = compare(read_directory_files(offline), read_directory_files(kaggle), PROFILE)
        self.assertEqual(report["disposition"], "INSUFFICIENT_EVIDENCE")
        self.assertIsNotNone(report["files"][0]["kaggle_parse_error"])

    def test_missing_file_is_insufficient(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            offline = root / "offline"
            kaggle = root / "kaggle"
            _tree(offline, BASE_CONFIG, BASE_GENERATION, BASE_TOKENIZER)
            _tree(kaggle, BASE_CONFIG, BASE_GENERATION, BASE_TOKENIZER)
            (kaggle / "tokenizer_config.json").unlink()
            from compare_candidate_a_metadata import read_directory_files

            report = compare(read_directory_files(offline), read_directory_files(kaggle), PROFILE)
        self.assertEqual(report["disposition"], "INSUFFICIENT_EVIDENCE")

    def test_observation_round_trip_preserves_bytes(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            package = root / "pkg"
            _tree(package, BASE_CONFIG, BASE_GENERATION, BASE_TOKENIZER)
            observation = root / "observation.json"
            emit_observation(package, "resource", observation, None)
            payload = json.loads(observation.read_text(encoding="utf-8"))
            self.assertEqual(payload["kind"], "observed_runtime_snapshot")
            self.assertNotIn("observed_at", payload)
            from compare_candidate_a_metadata import read_directory_files, read_observation

            observed, _meta = read_observation(observation)
            report = compare(read_directory_files(package), observed, PROFILE)
        self.assertEqual(report["disposition"], "BYTE_IDENTICAL")

    def test_profile_loader_rejects_non_object(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "profile.json"
            path.write_text("[]", encoding="utf-8")
            with self.assertRaises(ValueError):
                load_profile(path)


if __name__ == "__main__":
    unittest.main()
