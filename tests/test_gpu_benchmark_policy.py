"""CPU tests for Stage-A benchmark policy. No GPU or model weights."""

from __future__ import annotations

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hf_causal_lm_gpu_benchmark import (
    BENCHMARK_VERSION,
    atomic_write_json,
    compare_artifact_manifest,
    effective_eos_token_ids,
    enforce_profile,
)


def profile() -> dict:
    return {
        "profile_id": "candidate-a",
        "artifact_manifest_sha256": "abc",
        "trust_remote_code": False,
        "local_files_only": True,
        "seed": 42,
        "max_new_tokens": 120,
        "warmup_runs": 1,
        "measure_runs": 3,
        "generation": {"do_sample": False, "num_beams": 1},
        "quantization_method": "awq",
    }


class BenchmarkPolicyTests(unittest.TestCase):
    def test_multi_eos_is_preserved(self) -> None:
        self.assertEqual(effective_eos_token_ids([151645, 151643], 151643), [151645, 151643])
        self.assertEqual(effective_eos_token_ids(None, 151643), 151643)

    def test_profile_rejects_single_measured_run_and_remote_code(self) -> None:
        requested = {
            "profile_id": "candidate-a",
            "trust_remote_code": False,
            "max_new_tokens": 120,
            "warmup_runs": 1,
            "measure_runs": 1,
            "seed": 42,
        }
        errors = enforce_profile(profile(), requested)
        self.assertTrue(any("measure_runs" in item for item in errors))
        remote = profile()
        remote["trust_remote_code"] = True
        requested["measure_runs"] = 3
        self.assertTrue(any("trust_remote_code" in item for item in enforce_profile(remote, requested)))

    def test_manifest_mismatch_and_atomic_record(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "config.json").write_text("{}", encoding="utf-8")
            manifest = {
                "artifact_manifest_sha256": "0" * 64,
                "portable_load_bearing_files": [
                    {"path": "config.json", "size_bytes": 2, "sha256": "0" * 64}
                ],
            }
            errors = compare_artifact_manifest(root, manifest)
            self.assertTrue(any("mismatch" in item for item in errors))
            target = root / "result.json"
            atomic_write_json(target, {"status": "RUNNING"})
            atomic_write_json(target, {"status": "FAIL"})
            self.assertIn("FAIL", target.read_text(encoding="utf-8"))
            self.assertEqual(list(root.glob("*.partial")), [])

    def test_version_constant(self) -> None:
        self.assertEqual(BENCHMARK_VERSION, "stage-a-infrastructure-v1")


if __name__ == "__main__":
    unittest.main()
