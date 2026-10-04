"""Synthetic tests for the hardened model-package gate."""

from __future__ import annotations

import json
import struct
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from verify_hf_model_package import (
    VERIFIER_VERSION,
    atomic_write,
    parse_json_bytes,
    verify_package,
)


def _safetensors(tensors: dict) -> bytes:
    header = json.dumps(tensors).encode("utf-8")
    return struct.pack("<Q", len(header)) + header + b"\x00" * 8


def _package(root: Path, *, config: dict | None = None, raw_config: bytes | None = None) -> None:
    if raw_config is None:
        payload = config or {
            "model_type": "qwen2",
            "architectures": ["Qwen2ForCausalLM"],
            "max_position_embeddings": 32,
            "vocab_size": 4,
            "quantization_config": {"quant_method": "awq", "bits": 4},
        }
        (root / "config.json").write_text(json.dumps(payload), encoding="utf-8")
    else:
        (root / "config.json").write_bytes(raw_config)
    (root / "generation_config.json").write_text("{}", encoding="utf-8")
    (root / "tokenizer_config.json").write_text(
        json.dumps(
            {
                "tokenizer_class": "Qwen2Tokenizer",
                "model_max_length": 32,
                "chat_template": "template",
            }
        ),
        encoding="utf-8",
    )
    (root / "vocab.json").write_text('{"a": 1}', encoding="utf-8")
    (root / "merges.txt").write_text("a b\n", encoding="utf-8")
    (root / "tokenizer.json").write_text(json.dumps({"model": {"vocab": {"a": 1}}}), encoding="utf-8")
    header = {
        "weight": {"dtype": "I32", "shape": [2], "data_offsets": [0, 8]},
    }
    (root / "model.safetensors").write_bytes(_safetensors(header))
    (root / "model.safetensors.index.json").write_text(
        json.dumps({"weight_map": {"weight": "model.safetensors"}}),
        encoding="utf-8",
    )
    cache = root / ".cache" / "huggingface" / "trees"
    cache.mkdir(parents=True)
    (cache / "abc.json").write_text(
        json.dumps(
            {
                "files": {
                    "config.json": {"size": (root / "config.json").stat().st_size},
                    "generation_config.json": {"size": (root / "generation_config.json").stat().st_size},
                    "tokenizer_config.json": {"size": (root / "tokenizer_config.json").stat().st_size},
                    "vocab.json": {"size": (root / "vocab.json").stat().st_size},
                    "merges.txt": {"size": (root / "merges.txt").stat().st_size},
                    "tokenizer.json": {"size": (root / "tokenizer.json").stat().st_size},
                    "model.safetensors": {"size": (root / "model.safetensors").stat().st_size},
                    "model.safetensors.index.json": {
                        "size": (root / "model.safetensors.index.json").stat().st_size
                    },
                }
            }
        ),
        encoding="utf-8",
    )


class VerifierTests(unittest.TestCase):
    def test_duplicate_and_non_finite_json_are_rejected(self) -> None:
        with self.assertRaises(Exception) as duplicate:
            parse_json_bytes(b'{"a": 1, "a": 2}', label="sample")
        self.assertIn("duplicate", str(duplicate.exception))
        with self.assertRaises(Exception) as non_finite:
            parse_json_bytes(b'{"a": NaN}', label="sample")
        self.assertIn("non-finite", str(non_finite.exception))
        with self.assertRaises(Exception) as malformed:
            parse_json_bytes(b"{", label="sample")
        self.assertIn("malformed JSON", str(malformed.exception))

    def test_omitted_expectations_fail(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _package(root)
            result = verify_package(
                root,
                expect_model_type=None,
                expect_architecture="Qwen2ForCausalLM",
                expect_quantization="awq",
                source_revision="abc",
            )
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("omitted" in item for item in result["errors"]))

    def test_valid_package_has_versioned_identity(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _package(root)
            result = verify_package(
                root,
                expect_model_type="qwen2",
                expect_architecture="Qwen2ForCausalLM",
                expect_quantization="awq",
                source_revision="abc",
            )
        self.assertEqual(result["status"], "PASS", result["errors"])
        self.assertEqual(result["verifier_version"], VERIFIER_VERSION)
        self.assertEqual(len(result["artifact_manifest_sha256"]), 64)
        self.assertNotIn(".cache/huggingface/trees/abc.json", [item["path"] for item in result["portable_load_bearing_files"]])

    def test_remote_code_symlink_and_overlap_fail(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _package(
                root,
                config={
                    "model_type": "qwen2",
                    "architectures": ["Qwen2ForCausalLM"],
                    "max_position_embeddings": 32,
                    "quantization_config": {"quant_method": "awq", "bits": 4},
                    "auto_map": {"AutoModel": "custom.py"},
                },
            )
            result = verify_package(
                root,
                expect_model_type="qwen2",
                expect_architecture="Qwen2ForCausalLM",
                expect_quantization="awq",
                source_revision="abc",
            )
        self.assertEqual(result["status"], "FAIL")
        self.assertTrue(any("auto_map" in item for item in result["errors"]))

    def test_safetensors_overlap_is_rejected(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _package(root)
            bad = {
                "a": {"dtype": "I32", "shape": [2], "data_offsets": [0, 8]},
                "b": {"dtype": "I32", "shape": [1], "data_offsets": [4, 8]},
            }
            (root / "model.safetensors").write_bytes(_safetensors(bad))
            (root / "model.safetensors.index.json").write_text(
                json.dumps({"weight_map": {"a": "model.safetensors", "b": "model.safetensors"}}),
                encoding="utf-8",
            )
            tree = json.loads((root / ".cache/huggingface/trees/abc.json").read_text(encoding="utf-8"))
            tree["files"]["model.safetensors"]["size"] = (root / "model.safetensors").stat().st_size
            tree["files"]["model.safetensors.index.json"]["size"] = (
                root / "model.safetensors.index.json"
            ).stat().st_size
            (root / ".cache/huggingface/trees/abc.json").write_text(json.dumps(tree), encoding="utf-8")
            result = verify_package(
                root,
                expect_model_type="qwen2",
                expect_architecture="Qwen2ForCausalLM",
                expect_quantization="awq",
                source_revision="abc",
            )
        self.assertTrue(any("overlap" in item for item in result["errors"]))

    def test_json_output_refuses_model_directory(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _package(root)
            code = __import__("verify_hf_model_package").main(
                ["--model-dir", str(root), "--json-output", str(root / "config.json")]
            )
        self.assertEqual(code, 1)

    def test_frozen_manifest_binds_revision_without_cache(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            _package(root)
            first = verify_package(
                root,
                expect_model_type="qwen2",
                expect_architecture="Qwen2ForCausalLM",
                expect_quantization="awq",
                source_revision="abc",
            )
            self.assertEqual(first["status"], "PASS", first["errors"])
            manifest = {
                "upstream_revision": "abc",
                "artifact_manifest_sha256": first["artifact_manifest_sha256"],
                "portable_load_bearing_files": first["portable_load_bearing_files"],
            }
            cache = root / ".cache"
            for path in sorted(cache.rglob("*"), reverse=True):
                if path.is_file():
                    path.unlink()
                elif path.is_dir():
                    path.rmdir()
            second = verify_package(
                root,
                expect_model_type="qwen2",
                expect_architecture="Qwen2ForCausalLM",
                expect_quantization="awq",
                source_revision="abc",
                artifact_manifest=manifest,
            )
        self.assertEqual(second["status"], "PASS", second["errors"])
        self.assertEqual(second["source_revision_binding"], "frozen_artifact_manifest")

    def test_atomic_write_replaces_target(self) -> None:
        import tempfile

        with tempfile.TemporaryDirectory() as directory:
            target = Path(directory) / "record.json"
            atomic_write(target, b"{}\n")
            self.assertEqual(target.read_text(encoding="utf-8"), "{}\n")
            self.assertEqual(list(Path(directory).glob("*.partial")), [])


if __name__ == "__main__":
    unittest.main()
