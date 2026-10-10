"""Backport the GPTQModel v7.0.0 meta-device import fix onto 6.0.3.

The installed module evaluates ``_half_scalar_from_bits`` at import. That
function called ``Tensor.item()``, which raises under ``torch.device("meta")``.
Transformers AWQ enters that context before importing GPTQModel.

Upstream reference: ModelCloud/GPTQModel commit message
"Fix exllamav3_torch import under meta-device context" in v7.0.0
(pull request 2825). The same function body is unchanged in v7.5.0.
This patch does not take the later NPU shift helpers or the permutation
refactor. Those are not on the import path that failed.
"""

from __future__ import annotations

import hashlib
from pathlib import Path


ORIGINAL_SHA256 = "99110c7544e948422a062fa7d5888e599fab327db11e16173404674697af555e"
OLD_FUNCTION = (
    "def _half_scalar_from_bits(bits: int) -> float:\n"
    "    return float(torch.tensor([bits], dtype=torch.uint16).view(torch.float16).item())\n"
)
NEW_FUNCTION = (
    "def _half_scalar_from_bits(bits: int) -> float:\n"
    "    # Convert a uint16 bit pattern to its IEEE-754 binary16 (float16) value\n"
    "    # without allocating a torch tensor. The previous implementation used\n"
    "    # ``torch.tensor([bits], dtype=torch.uint16).view(torch.float16).item()``\n"
    "    # at module import, which fails under a meta-device preload context with\n"
    "    # ``RuntimeError: Tensor.item() cannot be called on meta tensors``. The\n"
    "    # transformers AWQ pathway (``replace_with_awq_linear``) imports\n"
    "    # ``gptqmodel.quantization`` inside ``with torch.device('meta'):``, which\n"
    "    # triggered the failure for any GPTQ load on transformers >= 5.6.\n"
    "    #\n"
    "    # ``struct`` format ``<e`` is IEEE-754 binary16 little-endian and matches\n"
    "    # ``torch.float16``'s byte layout on all supported platforms (x86_64 /\n"
    "    # aarch64). The conversion is bit-equivalent to the tensor-based path.\n"
    "    packed = struct.pack(\"<H\", int(bits) & 0xFFFF)\n"
    "    return float(struct.unpack(\"<e\", packed)[0])\n"
)
OLD_IMPORT = "import math\nfrom functools import lru_cache\n"
NEW_IMPORT = "import math\nimport struct\nfrom functools import lru_cache\n"


def sha256_text(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def patch_source(text: str) -> str:
    if text.count(OLD_FUNCTION) != 1:
        raise ValueError("expected exactly one torch-based _half_scalar_from_bits")
    if text.count(OLD_IMPORT) != 1:
        raise ValueError("expected exactly one math import anchor")
    if "import struct\n" in text:
        raise ValueError("struct is already imported")
    patched = text.replace(OLD_IMPORT, NEW_IMPORT, 1).replace(OLD_FUNCTION, NEW_FUNCTION, 1)
    if patched == text:
        raise ValueError("patch produced no change")
    return patched


def patch_file(path: Path, *, expected_original_sha256: str = ORIGINAL_SHA256) -> dict[str, object]:
    original = path.read_bytes()
    original_sha256 = hashlib.sha256(original).hexdigest()
    if original_sha256 != expected_original_sha256:
        raise ValueError(f"exllamav3_torch.py sha256 is {original_sha256}, expected {expected_original_sha256}")
    patched = patch_source(original.decode("utf-8"))
    path.write_text(patched, encoding="utf-8", newline="")
    patched_bytes = path.read_bytes()
    return {
        "original_bytes": len(original),
        "original_sha256": original_sha256,
        "patched_bytes": len(patched_bytes),
        "patched_sha256": hashlib.sha256(patched_bytes).hexdigest(),
    }
