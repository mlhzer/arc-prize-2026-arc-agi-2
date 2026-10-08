#!/usr/bin/env python3
"""Offline installer for the Candidate A GPTQModel recovery artifacts.

The caller must pass --dependency-dir. That directory must contain the six
Kaggle transport files for mlhzer/arc-candidate-a-offline-dependencies.
The script hashes those transport files, copies the verified bytes into a
temporary directory under /kaggle/working using canonical pip filenames, and
installs only those copies with pip --no-index and --no-deps. Source
distributions also use --no-build-isolation. This script does not modify
--dependency-dir, load a model, run Stage A, or modify the qualification
diagnostic.
"""

from __future__ import annotations

import argparse
import hashlib
import importlib
import importlib.metadata
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path
from typing import Any


INSTALLER_NAME = "candidate-a-gptqmodel-offline-install"
EXTENSION_MODULE = "gptqmodel_exllamav2_awq_kernels"
KAGGLE_WORKING = Path("/kaggle/working")
PROTECTED_DISTRIBUTIONS = (
    "torch",
    "transformers",
    "accelerate",
    "numpy",
    "safetensors",
    "setuptools",
    "wheel",
    "protobuf",
    "torchao",
    "datasets",
    "pyarrow",
    "dill",
)
IMPORT_NAMES = (
    "gptqmodel",
    "pcre",
    "logbar",
    "tokenicer",
    "device_smi",
    "defuser",
)
ARTIFACTS = (
    {
        "label": "GPTQModel",
        "artifact_type": "wheel",
        "transport_filename": "gptqmodel-6.0.3cu128torch2.11-cp313-cp313-linux_x86_64.offline",
        "install_filename": "gptqmodel-6.0.3+cu128torch2.11-cp313-cp313-linux_x86_64.whl",
        "sha256": "cd52616d03a3cc83cb5cf3e081ee958598493195240c853ec428b60debed1d23",
        "distribution": "GPTQModel",
        "no_build_isolation": False,
    },
    {
        "label": "LogBar",
        "artifact_type": "sdist",
        "transport_filename": "logbar-0.4.14.offline",
        "install_filename": "logbar-0.4.14.tar.gz",
        "sha256": "4ab9ad3896a297562937187204f5a84e81b869039848dd5ea19b1ad966fdf3fc",
        "distribution": "LogBar",
        "no_build_isolation": True,
    },
    {
        "label": "TokeNicer",
        "artifact_type": "sdist",
        "transport_filename": "tokenicer-0.0.14.offline",
        "install_filename": "tokenicer-0.0.14.tar.gz",
        "sha256": "ef4d8346e1cc747f2c7854eb6510b6fe95d09941ed33b4a89ea1f1bbb7b849d0",
        "distribution": "TokeNicer",
        "no_build_isolation": True,
    },
    {
        "label": "Device-SMI",
        "artifact_type": "sdist",
        "transport_filename": "device_smi-0.5.7.offline",
        "install_filename": "device_smi-0.5.7.tar.gz",
        "sha256": "0e46ce3379e5e879d6a04b9266b9896cbbbfae3d62b22bba2ae2c9299b5a6469",
        "distribution": "Device-SMI",
        "no_build_isolation": True,
    },
    {
        "label": "Defuser",
        "artifact_type": "sdist",
        "transport_filename": "defuser-0.0.28.offline",
        "install_filename": "defuser-0.0.28.tar.gz",
        "sha256": "e8cd3805dc9189a0ea8151b17eea9b8bc2223861b26687f85da7ed00803b7c40",
        "distribution": "Defuser",
        "no_build_isolation": True,
    },
    {
        "label": "PyPcre",
        "artifact_type": "sdist",
        "transport_filename": "pypcre-0.6.2.offline",
        "install_filename": "pypcre-0.6.2.tar.gz",
        "sha256": "c6925d4a0af2fa27a24656bf02cac4d75e0a00fdf2c70a1b8d4cc99c32d0c57c",
        "distribution": "PyPcre",
        "no_build_isolation": True,
    },
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        while True:
            chunk = handle.read(8 * 1024 * 1024)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


def atomic_write(path: Path, data: bytes) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    descriptor, temporary_name = tempfile.mkstemp(prefix=f".{path.name}.", suffix=".partial", dir=path.parent)
    temporary = Path(temporary_name)
    try:
        with os.fdopen(descriptor, "wb") as handle:
            handle.write(data)
            handle.flush()
            os.fsync(handle.fileno())
        os.replace(temporary, path)
    except Exception:
        temporary.unlink(missing_ok=True)
        raise


def write_json(path: Path, payload: dict[str, Any]) -> None:
    encoded = (json.dumps(payload, indent=2, ensure_ascii=False, sort_keys=True, allow_nan=False) + "\n").encode("utf-8")
    atomic_write(path, encoded)


def distribution_version(name: str) -> str | None:
    try:
        return importlib.metadata.version(name)
    except importlib.metadata.PackageNotFoundError:
        return None


def pip_version_text() -> str:
    completed = subprocess.run(
        [sys.executable, "-m", "pip", "--isolated", "--disable-pip-version-check", "--version"],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    text = (completed.stdout or completed.stderr).strip()
    if completed.returncode != 0:
        return f"unavailable: {text}"
    return text


def collect_runtime() -> dict[str, Any]:
    snapshot: dict[str, Any] = {
        "python_version": platform_python_version(),
        "pip_version": pip_version_text(),
        "torch_version": None,
        "transformers_version": distribution_version("transformers"),
        "cuda_available": False,
        "cuda_version": None,
        "gpu_count": None,
        "gpu_names": [],
        "torch_error": None,
    }
    try:
        import torch
    except Exception as exc:
        snapshot["torch_error"] = f"{type(exc).__name__}: {exc}"
        return snapshot
    snapshot["torch_version"] = torch.__version__
    snapshot["cuda_version"] = torch.version.cuda
    snapshot["cuda_available"] = bool(torch.cuda.is_available())
    if snapshot["cuda_available"]:
        names = [torch.cuda.get_device_name(index) for index in range(torch.cuda.device_count())]
        snapshot["gpu_names"] = names
        snapshot["gpu_count"] = len(names)
    else:
        snapshot["gpu_count"] = 0
    return snapshot


def platform_python_version() -> str:
    return sys.version.split()[0]


def print_runtime(snapshot: dict[str, Any]) -> None:
    print(f"python: {snapshot['python_version']}")
    print(f"pip: {snapshot['pip_version']}")
    if snapshot["torch_error"]:
        print(f"torch: unavailable ({snapshot['torch_error']})")
    else:
        print(f"torch: {snapshot['torch_version']}")
    print(f"transformers: {snapshot['transformers_version']}")
    print(f"cuda_available: {snapshot['cuda_available']}")
    print(f"cuda_version: {snapshot['cuda_version']}")
    print(f"gpu_count: {snapshot['gpu_count']}")
    for index, name in enumerate(snapshot["gpu_names"]):
        print(f"gpu_{index}: {name}")


def same_sha256(observed: str | None, expected: str) -> bool:
    return observed is not None and observed.lower() == expected.lower()


def verification_result(observed: str | None, expected: str) -> str:
    if observed is None:
        return "missing"
    if same_sha256(observed, expected):
        return "match"
    return "mismatch"


def inspect_artifacts(directory: Path) -> list[dict[str, Any]]:
    rows: list[dict[str, Any]] = []
    for artifact in ARTIFACTS:
        path = directory / artifact["transport_filename"]
        observed = sha256_file(path) if path.is_file() else None
        verification = verification_result(observed, artifact["sha256"])
        rows.append(
            {
                "artifact_type": artifact["artifact_type"],
                "distribution": artifact["distribution"],
                "expected_sha256": artifact["sha256"],
                "filename": artifact["transport_filename"],
                "install_filename": artifact["install_filename"],
                "label": artifact["label"],
                "matches": verification == "match",
                "materialized_sha256": None,
                "materialized_verification": "not_copied",
                "observed_sha256": observed,
                "present": observed is not None,
                "transport_filename": artifact["transport_filename"],
                "verification": verification,
            }
        )
    return rows


def artifact_errors(rows: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    for row in rows:
        if not row["present"]:
            errors.append(f"missing artifact: {row['filename']}")
        elif not row["matches"]:
            errors.append(
                f"sha256 mismatch: {row['filename']} expected {row['expected_sha256']} observed {row['observed_sha256']}"
            )
    return errors


def build_pip_command(path: Path, *, no_build_isolation: bool) -> list[str]:
    if path.name.endswith(".offline"):
        raise RuntimeError("refusing to pass a .offline file to pip")
    command = [
        sys.executable,
        "-m",
        "pip",
        "install",
        "--isolated",
        "--no-index",
        "--no-deps",
        "--disable-pip-version-check",
    ]
    if no_build_isolation:
        command.append("--no-build-isolation")
    command.append(str(path))
    forbidden = {"--upgrade", "-U", "--index-url", "--extra-index-url"}
    if forbidden.intersection(command):
        raise RuntimeError("refusing a pip command that upgrades packages or selects an index")
    if any(part == "gptqmodel" or part.startswith("gptqmodel==") for part in command):
        raise RuntimeError("refusing an index install of gptqmodel")
    if any("://" in part for part in command):
        raise RuntimeError("refusing a pip command that contains a URL")
    return command


def pip_environment() -> dict[str, str]:
    env = os.environ.copy()
    env["PIP_DISABLE_PIP_VERSION_CHECK"] = "1"
    env["PIP_NO_INDEX"] = "1"
    env["HF_DATASETS_OFFLINE"] = "1"
    env["HF_HUB_OFFLINE"] = "1"
    env["TRANSFORMERS_OFFLINE"] = "1"
    for name in ("PIP_EXTRA_INDEX_URL", "PIP_INDEX_URL", "PIP_TRUSTED_HOST"):
        env.pop(name, None)
    return env


def make_materialization_directory() -> Path:
    if not KAGGLE_WORKING.is_dir():
        raise OSError("/kaggle/working is not a directory")
    return Path(tempfile.mkdtemp(prefix="candidate-a-gptqmodel-", dir=str(KAGGLE_WORKING)))


def materialize_verified_artifacts(source_dir: Path, destination: Path, rows: list[dict[str, Any]]) -> list[str]:
    errors: list[str] = []
    by_transport = {row["transport_filename"]: row for row in rows}
    for artifact in ARTIFACTS:
        install_name = artifact["install_filename"]
        if install_name.endswith(".offline"):
            raise RuntimeError(f"refusing to materialize an offline install filename: {install_name}")
        source = source_dir / artifact["transport_filename"]
        target = destination / install_name
        shutil.copyfile(source, target)
        observed = sha256_file(target)
        row = by_transport[artifact["transport_filename"]]
        row["materialized_sha256"] = observed
        row["materialized_verification"] = verification_result(observed, artifact["sha256"])
        if row["materialized_verification"] != "match":
            errors.append(
                f"materialized sha256 mismatch: {install_name} expected {artifact['sha256']} observed {observed}"
            )
    return errors


def remove_materialization_directory(path: Path | None) -> str | None:
    if path is None:
        return None
    try:
        shutil.rmtree(path)
    except Exception as exc:
        return f"{type(exc).__name__}: {exc}"
    return None


def install_artifacts(directory: Path) -> list[dict[str, Any]]:
    results: list[dict[str, Any]] = []
    for artifact in ARTIFACTS:
        path = directory / artifact["install_filename"]
        command = build_pip_command(path, no_build_isolation=bool(artifact["no_build_isolation"]))
        print(" ".join(command))
        completed = subprocess.run(
            command,
            check=False,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            env=pip_environment(),
        )
        stdout = completed.stdout or ""
        stderr = completed.stderr or ""
        if stdout:
            print(stdout, end="" if stdout.endswith("\n") else "\n")
        if stderr:
            print(stderr, end="" if stderr.endswith("\n") else "\n", file=sys.stderr)
        results.append(
            {
                "argv": command,
                "filename": artifact["install_filename"],
                "install_filename": artifact["install_filename"],
                "returncode": completed.returncode,
                "stderr": stderr,
                "stdout": stdout,
                "transport_filename": artifact["transport_filename"],
            }
        )
        if completed.returncode != 0:
            break
    return results


def installed_versions() -> dict[str, str | None]:
    return {artifact["distribution"]: distribution_version(artifact["distribution"]) for artifact in ARTIFACTS}


def print_installed_versions(versions: dict[str, str | None]) -> None:
    for artifact in ARTIFACTS:
        print(f"{artifact['label']}: {versions[artifact['distribution']]}")


def import_check(module_name: str) -> dict[str, Any]:
    try:
        module = importlib.import_module(module_name)
    except Exception as exc:
        return {"error": f"{type(exc).__name__}: {exc}", "file": None, "imported": False, "module": module_name}
    return {"error": None, "file": getattr(module, "__file__", None), "imported": True, "module": module_name}


def ldd_output(path: str | None) -> str | None:
    if not path:
        return None
    ldd = shutil.which("ldd")
    if ldd is None:
        return "ldd not available"
    completed = subprocess.run(
        [ldd, path],
        check=False,
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
    )
    return f"{completed.stdout or ''}{completed.stderr or ''}"


def protected_versions() -> dict[str, str | None]:
    return {name: distribution_version(name) for name in PROTECTED_DISTRIBUTIONS}


def base_report(dependency_dir: Path | None, runtime: dict[str, Any] | None) -> dict[str, Any]:
    runtime = runtime or {}
    return {
        "artifact_filenames": [artifact["transport_filename"] for artifact in ARTIFACTS],
        "artifacts": [],
        "cuda_version": runtime.get("cuda_version"),
        "dependency_dir": None if dependency_dir is None else str(dependency_dir),
        "expected_sha256": {artifact["transport_filename"]: artifact["sha256"] for artifact in ARTIFACTS},
        "install_filenames": [artifact["install_filename"] for artifact in ARTIFACTS],
        "extension_import_result": None,
        "extension_path": None,
        "gpu_count": runtime.get("gpu_count"),
        "gpu_names": list(runtime.get("gpu_names") or []),
        "imports": [],
        "installation_result": {"commands": [], "errors": [], "status": "not_started"},
        "installed_package_versions": {},
        "installer": INSTALLER_NAME,
        "ldd_output": None,
        "materialization_directory": None,
        "observed_sha256": {},
        "protected_package_versions_after": {},
        "protected_package_versions_before": {},
        "python_version": runtime.get("python_version"),
        "temporary_cleanup_error": None,
        "torch_version": runtime.get("torch_version"),
        "transformers_version": runtime.get("transformers_version"),
    }


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Install the six staged Candidate A GPTQModel artifacts from a local directory."
    )
    parser.add_argument(
        "--dependency-dir",
        required=True,
        type=Path,
        help="Directory containing the six Kaggle transport artifacts. No default path is set.",
    )
    parser.add_argument("--report", required=True, type=Path, help="Path of the JSON installation report.")
    args = parser.parse_args(argv)
    dependency_dir = args.dependency_dir
    report = base_report(dependency_dir, None)
    exit_code = 1
    materialized: Path | None = None
    try:
        if not dependency_dir.is_dir():
            report["installation_result"] = {
                "commands": [],
                "errors": [f"dependency directory does not exist: {dependency_dir}"],
                "status": "aborted_before_install",
            }
            return exit_code
        rows = inspect_artifacts(dependency_dir)
        report["artifacts"] = rows
        report["observed_sha256"] = {row["transport_filename"]: row["observed_sha256"] for row in rows}
        runtime = collect_runtime()
        report.update(
            {
                "cuda_version": runtime["cuda_version"],
                "gpu_count": runtime["gpu_count"],
                "gpu_names": runtime["gpu_names"],
                "python_version": runtime["python_version"],
                "torch_version": runtime["torch_version"],
                "transformers_version": runtime["transformers_version"],
            }
        )
        errors = artifact_errors(rows)
        if errors:
            print("\n".join(errors), file=sys.stderr)
            report["installation_result"] = {"commands": [], "errors": errors, "status": "aborted_before_install"}
            return exit_code
        print_runtime(runtime)
        before = protected_versions()
        report["protected_package_versions_before"] = before
        try:
            materialized = make_materialization_directory()
        except Exception as exc:
            report["installation_result"] = {
                "commands": [],
                "errors": [f"materialization directory failed: {type(exc).__name__}: {exc}"],
                "status": "aborted_before_install",
            }
            return exit_code
        report["materialization_directory"] = str(materialized)
        try:
            copy_errors = materialize_verified_artifacts(dependency_dir, materialized, rows)
        except Exception as exc:
            report["installation_result"] = {
                "commands": [],
                "errors": [f"materialization failed: {type(exc).__name__}: {exc}"],
                "status": "aborted_before_install",
            }
            return exit_code
        if copy_errors:
            print("\n".join(copy_errors), file=sys.stderr)
            report["installation_result"] = {"commands": [], "errors": copy_errors, "status": "aborted_before_install"}
            return exit_code
        commands = install_artifacts(materialized)
        versions = installed_versions()
        report["installed_package_versions"] = versions
        print_installed_versions(versions)
        imports = [import_check(name) for name in IMPORT_NAMES]
        extension = import_check(EXTENSION_MODULE)
        extension_path = extension["file"]
        libraries = ldd_output(extension_path)
        report["imports"] = imports
        report["extension_import_result"] = extension
        report["extension_path"] = extension_path
        report["ldd_output"] = libraries
        if libraries:
            print(libraries, end="" if libraries.endswith("\n") else "\n")
        after = protected_versions()
        report["protected_package_versions_after"] = after
        changed = [name for name in PROTECTED_DISTRIBUTIONS if before[name] != after[name]]
        install_errors = [f"pip install failed: {item['filename']}" for item in commands if item["returncode"] != 0]
        if changed:
            install_errors.append("protected package version changed: " + ", ".join(changed))
        status = "installed" if commands and not install_errors else "failed"
        report["installation_result"] = {"commands": commands, "errors": install_errors, "status": status}
        imports_ok = all(item["imported"] for item in imports) and extension["imported"]
        if status == "installed" and imports_ok and not changed:
            exit_code = 0
        return exit_code
    finally:
        report["temporary_cleanup_error"] = remove_materialization_directory(materialized)
        write_json(args.report, report)


if __name__ == "__main__":
    sys.exit(main())
