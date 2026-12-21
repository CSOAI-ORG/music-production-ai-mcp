"""Validate a specific source revision and its Python distributions before release."""

from __future__ import annotations

import argparse
import ast
import configparser
import hashlib
import json
import re
import subprocess
import tarfile
import urllib.error
import urllib.request
import zipfile
from email.parser import BytesParser
from pathlib import Path

import tomllib

ROOT = Path(__file__).resolve().parents[1]
NAME = "music-production-ai-mcp"
DIST_NAME = NAME.replace("-", "_")


def require(condition: bool, message: str) -> None:
    if not condition:
        raise ValueError(message)


class WithoutDocstrings(ast.NodeTransformer):
    def visit_FunctionDef(self, node: ast.FunctionDef) -> ast.FunctionDef:
        self.generic_visit(node)
        if (
            node.body
            and isinstance(node.body[0], ast.Expr)
            and isinstance(node.body[0].value, ast.Constant)
            and isinstance(node.body[0].value.value, str)
        ):
            node.body.pop(0)
        return node


def node_digest(node: ast.AST) -> str:
    return hashlib.sha256(ast.dump(node, include_attributes=False).encode()).hexdigest()


def check_calculations() -> dict[str, object]:
    baseline = json.loads((ROOT / "release/calculation-baseline-1.0.9.json").read_text())
    tree = WithoutDocstrings().visit(ast.parse((ROOT / "server.py").read_text()))
    functions = {
        node.name: node_digest(node)
        for node in tree.body
        if isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef))
    }
    require(functions == baseline["functions"], "Calculation functions differ from published 1.0.9")
    assignments = {}
    for node in tree.body:
        if isinstance(node, ast.Assign):
            for target in node.targets:
                if isinstance(target, ast.Name):
                    assignments[target.id] = node_digest(node.value)
        elif isinstance(node, ast.AnnAssign) and isinstance(node.target, ast.Name):
            assignments[node.target.id] = node_digest(node.value)
    expected = baseline["assignments"]
    require(
        all(assignments.get(name) == digest for name, digest in expected.items()),
        "Calculation tables or local limits differ from published 1.0.9",
    )
    require(
        set(assignments) == set(expected) | {"MEOK_STRIPE_UPGRADE"},
        "Unexpected top-level calculation assignment",
    )
    return {"functions": len(functions), "assignments": len(expected), "reference": "1.0.9"}


def check_source(
    version: str,
    source_sha: str | None = None,
    require_clean: bool = False,
    check_unpublished: bool = False,
) -> dict[str, object]:
    require(re.fullmatch(r"\d+\.\d+\.\d+", version), "Expected a three-part release version")
    project = tomllib.loads((ROOT / "pyproject.toml").read_text())["project"]
    require(project["name"] == NAME, "Wrong project name")
    require(project["version"] == version, "Source version does not match requested release")
    require(project["dependencies"] == ["mcp>=1.0.0,<2"], "Unexpected MCP dependency policy")
    require(
        project["scripts"] == {"music_production_ai_mcp": "server:main"},
        "Unexpected console entry point",
    )
    registry = json.loads((ROOT / "server.json").read_text())
    require(registry["version"] == version, "Registry version differs")
    packages = [item for item in registry["packages"] if item["registryType"] == "pypi"]
    require(
        len(packages) == 1
        and packages[0]["identifier"] == NAME
        and packages[0]["version"] == version,
        "Registry package does not match the release",
    )
    head = subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=ROOT, text=True).strip()
    if source_sha is not None:
        require(re.fullmatch(r"[0-9a-f]{40}", source_sha), "Expected a full source commit")
        require(head == source_sha, "Checkout does not match the requested source commit")
    dirty = subprocess.check_output(
        ["git", "status", "--porcelain", "--untracked-files=no"], cwd=ROOT, text=True
    ).strip()
    require(not require_clean or not dirty, "Tracked source differs from the checked-out commit")
    calculations = check_calculations()
    if check_unpublished:
        url = f"https://pypi.org/pypi/{NAME}/{version}/json"
        try:
            with urllib.request.urlopen(url, timeout=20):
                raise ValueError("Requested version is already published; refusing a second upload")
        except urllib.error.HTTPError as exc:
            if exc.code != 404:
                raise ValueError(f"PyPI version check failed with HTTP {exc.code}") from exc
    return {
        "version": version,
        "source_sha": head,
        "tracked_source_dirty": bool(dirty),
        "calculation_baseline": calculations,
        "unpublished_checked": check_unpublished,
    }


def check_metadata(data: bytes, version: str) -> None:
    metadata = BytesParser().parsebytes(data)
    require(metadata["Name"].replace("_", "-").lower() == NAME, "Wrong distribution name")
    require(metadata["Version"] == version, "Wrong distribution version")
    require(metadata["Requires-Python"] == ">=3.10", "Python support changed unexpectedly")
    dependencies = metadata.get_all("Requires-Dist", [])
    require(
        len(dependencies) == 1
        and dependencies[0].replace(" ", "") in {"mcp<2,>=1.0.0", "mcp>=1.0.0,<2"},
        "Built MCP dependency does not match the source policy",
    )
    description = metadata.get_payload()
    require("MCP Scorecard:" not in description, "Old score badge is present")
    require("compliance** built-in" not in description, "Old compliance claim is present")


def check_distributions(directory: Path, version: str) -> list[dict[str, object]]:
    wheel = directory / f"{DIST_NAME}-{version}-py3-none-any.whl"
    source = directory / f"{DIST_NAME}-{version}.tar.gz"
    require(
        wheel.is_file() and source.is_file(), "Expected exactly one wheel and one source archive"
    )
    require(set(directory.iterdir()) == {wheel, source}, "Unexpected file in upload directory")
    with zipfile.ZipFile(wheel) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)), "Duplicate wheel members")
        for filename in ("server.py", "auth_middleware.py"):
            require(
                archive.read(filename) == (ROOT / filename).read_bytes(),
                f"Wheel source differs: {filename}",
            )
        metadata_name = f"{DIST_NAME}-{version}.dist-info/METADATA"
        check_metadata(archive.read(metadata_name), version)
        entrypoints = configparser.ConfigParser()
        entrypoints.read_string(
            archive.read(f"{DIST_NAME}-{version}.dist-info/entry_points.txt").decode()
        )
        require(
            dict(entrypoints["console_scripts"]) == {"music_production_ai_mcp": "server:main"},
            "Built console entry point differs",
        )
    prefix = f"{DIST_NAME}-{version}/"
    with tarfile.open(source, "r:gz") as archive:
        names = archive.getnames()
        require(len(names) == len(set(names)), "Duplicate source archive members")
        for filename in (
            "server.py",
            "auth_middleware.py",
            "README.md",
            "pyproject.toml",
            "server.json",
            "RELEASE.md",
            "scripts/verify_release.py",
            "scripts/smoke_installed.py",
            "release/calculation-baseline-1.0.9.json",
            ".github/workflows/pypi-publish.yml",
        ):
            member = archive.extractfile(prefix + filename)
            require(
                member is not None and member.read() == (ROOT / filename).read_bytes(),
                f"Source archive differs: {filename}",
            )
        metadata = archive.extractfile(prefix + "PKG-INFO")
        require(metadata is not None, "Missing source archive metadata")
        check_metadata(metadata.read(), version)
    return [
        {
            "filename": path.name,
            "sha256": hashlib.sha256(path.read_bytes()).hexdigest(),
            "bytes": path.stat().st_size,
        }
        for path in (wheel, source)
    ]


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", required=True)
    parser.add_argument("--source-sha")
    parser.add_argument("--require-clean", action="store_true")
    parser.add_argument("--check-unpublished", action="store_true")
    parser.add_argument("--dist-dir", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    try:
        record = check_source(
            args.version, args.source_sha, args.require_clean, args.check_unpublished
        )
        if args.dist_dir is not None:
            record["distributions"] = check_distributions(args.dist_dir, args.version)
        record.update(state="VERIFIED_RELEASE_CANDIDATE", published=False)
        if args.output:
            args.output.parent.mkdir(parents=True, exist_ok=True)
            args.output.write_text(json.dumps(record, indent=2) + "\n")
        print(json.dumps(record))
        return 0
    except (ValueError, OSError, KeyError, urllib.error.URLError) as exc:
        print(json.dumps({"state": "REFUSED", "reason": str(exc), "published": False}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
