"""The GPTQModel 6.0.3 meta-device import fix is the v7.0.0 function."""

from __future__ import annotations

import importlib.util
import struct
import sys
import tempfile
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
MODULE_PATH = ROOT / "kaggle" / "qualification" / "patch_exllamav3_meta.py"
WHEEL_SOURCE = Path(
    r"C:\dev\arc-prize-2026\_records\kaggle\provenance-recovery-2026-10-10\gptqmodel-6.0.3-extract\exllamav3_torch.py"
)
UPSTREAM = Path(r"C:\dev\arc-prize-2026\_records\kaggle\provenance-recovery-2026-10-10\upstream\v7.0.0.py")


def load_patch():
    spec = importlib.util.spec_from_file_location("patch_exllamav3_meta", MODULE_PATH)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


class MetaPatchTests(unittest.TestCase):
    def test_function_matches_v7_and_survives_meta_device(self) -> None:
        patch = load_patch()
        upstream = UPSTREAM.read_text(encoding="utf-8")
        start = upstream.index("def _half_scalar_from_bits")
        end = upstream.index("\n\n_EXL3_MUL1_INV")
        self.assertEqual(patch.NEW_FUNCTION.rstrip("\n"), upstream[start:end].rstrip("\n"))
        original = WHEEL_SOURCE.read_text(encoding="utf-8")
        patched = patch.patch_source(original)
        self.assertIn("import struct\n", patched)
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "exllamav3_torch.py"
            path.write_text(original, encoding="utf-8", newline="\n")
            result = patch.patch_file(path)
        self.assertEqual(result["original_sha256"], patch.ORIGINAL_SHA256)
        self.assertEqual(result["patched_sha256"], "3d6fbcdb27212db5e20e58b11304c7f47392c18fe21e039e9b267ab05e4646f0")
        namespace = {"struct": struct}
        exec(patch.NEW_FUNCTION, namespace)
        new = namespace["_half_scalar_from_bits"]
        try:
            import torch
        except ModuleNotFoundError:
            self.fail("torch is required to reproduce the meta-device failure")
        with torch.device("meta"):
            with self.assertRaises(RuntimeError):
                float(torch.tensor([0x1EEE], dtype=torch.uint16).view(torch.float16).item())
            self.assertEqual(new(0x1EEE), struct.unpack("<e", struct.pack("<H", 0x1EEE))[0])
        outside = float(torch.tensor([0x1EEE], dtype=torch.uint16).view(torch.float16).item())
        self.assertEqual(new(0x1EEE), outside)
        self.assertEqual(new(0xC931), float(torch.tensor([0xC931], dtype=torch.uint16).view(torch.float16).item()))


if __name__ == "__main__":
    unittest.main()
