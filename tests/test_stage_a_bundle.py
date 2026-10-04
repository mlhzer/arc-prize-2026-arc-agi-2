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

    def test_profile_prompt_matches_benchmark(self) -> None:
        import json

        profile = json.loads((ROOT / "configs" / "model-identity" / "candidate-a-profile.json").read_text(encoding="utf-8"))
        self.assertEqual(profile["prompt"]["system"], SYSTEM_PROMPT)
        self.assertEqual(profile["prompt"]["user"], TEST_PROMPT)
        self.assertEqual(profile["measure_runs"], 3)
        self.assertFalse(profile["trust_remote_code"])


if __name__ == "__main__":
    unittest.main()
