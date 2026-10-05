"""The Stage-A bundle must stay a byte copy of the frozen sources."""

from __future__ import annotations

import hashlib
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hf_causal_lm_gpu_benchmark import SYSTEM_PROMPT, TEST_PROMPT


ROOT = Path(__file__).resolve().parents[1]
BUNDLE = ROOT / "kaggle" / "stage-a-candidate-a"


def sha256(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


class StageABundleTests(unittest.TestCase):
    def test_bundle_matches_repository_sources(self) -> None:
        pairs = {
            "verify_hf_model_package.py": ROOT / "verify_hf_model_package.py",
            "hf_causal_lm_gpu_benchmark.py": ROOT / "hf_causal_lm_gpu_benchmark.py",
            "candidate-a-artifact.json": ROOT / "configs" / "model-identity" / "candidate-a-artifact.json",
            "candidate-a-profile.json": ROOT / "configs" / "model-identity" / "candidate-a-profile.json",
        }
        for name, source in pairs.items():
            self.assertEqual(sha256(BUNDLE / name), sha256(source), name)

    def test_selection_requires_exactly_one_manifest_match(self) -> None:
        import json
        import tempfile

        sys.path.insert(0, str(BUNDLE))
        import stage_a
        from tests.test_model_package_verifier import _package
        from verify_hf_model_package import verify_package

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            good = root / "good"
            bad = root / "bad"
            good.mkdir()
            bad.mkdir()
            _package(good)
            _package(bad)
            revision = "eb3172f06a6d6b3a15f08947b0668d782e4d2d2c"
            for package in (good, bad):
                tree = package / ".cache" / "huggingface" / "trees" / "abc.json"
                tree.rename(tree.with_name(revision + ".json"))
            (bad / "config.json").write_text('{"model_type": "other"}', encoding="utf-8")
            passed = verify_package(
                good,
                expect_model_type="qwen2",
                expect_architecture="Qwen2ForCausalLM",
                expect_quantization="awq",
                source_revision=revision,
            )
            self.assertEqual(passed["status"], "PASS", passed["errors"])
            manifest_path = root / "manifest.json"
            manifest_path.write_text(
                json.dumps(
                    {
                        "upstream_revision": revision,
                        "artifact_manifest_sha256": passed["artifact_manifest_sha256"],
                        "portable_load_bearing_files": passed["portable_load_bearing_files"],
                    }
                ),
                encoding="utf-8",
            )
            selected, report = stage_a.select_verified_package(manifest_path, search_root=root)
            self.assertEqual(selected, good)
            self.assertEqual(report["status"], "PASS")
            none, failed = stage_a.select_verified_package(manifest_path, search_root=bad)
            self.assertIsNone(none)
            self.assertEqual(failed["status"], "FAIL")

    def test_profile_prompt_matches_benchmark(self) -> None:
        import json

        profile = json.loads((ROOT / "configs" / "model-identity" / "candidate-a-profile.json").read_text(encoding="utf-8"))
        self.assertEqual(profile["prompt"]["system"], SYSTEM_PROMPT)
        self.assertEqual(profile["prompt"]["user"], TEST_PROMPT)
        self.assertEqual(profile["measure_runs"], 3)
        self.assertFalse(profile["trust_remote_code"])


if __name__ == "__main__":
    unittest.main()
