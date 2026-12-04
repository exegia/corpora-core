"""Isolated Doc4CF operations on an exported Text-Fabric corpus."""

import argparse
import json
import shutil
import subprocess
import sys
import tempfile
from importlib.resources import files
from pathlib import Path

from jsonschema import Draft202012Validator
from doc4cf.providers import PROVIDERS
from corpora_schema_types.doc4cf import Doc4cfVerdict


def validate_inventory(inventory):
    schema = files("doc4cf").joinpath("schemas/dataset-inventory-1.0.schema.json")
    Draft202012Validator(json.loads(schema.read_text())).validate(inventory)


def tei_verdict(inventory):
    validate_inventory(inventory)
    structure = inventory["structure"]
    counts = {
        t["name"]: t["node_count"] for t in structure["node_types_in_corpus_order"]
    }
    findings = []
    if structure["slot_type"] != "character":
        findings.append(
            {
                "feature": "otype",
                "expected_slot": "character",
                "observed_slot": structure["slot_type"],
            }
        )
    features = inventory["features"]
    for name, node_type in (("text", "character"), ("tei_tag", "element")):
        feature = features.get(name, {})
        expected = counts.get(node_type, 0)
        observed = feature.get("sources", {})
        if (
            not expected
            or feature.get("kind") != "node"
            or observed != {node_type: expected}
        ):
            findings.append(
                {
                    "feature": name,
                    "expected": {node_type: expected},
                    "observed": observed,
                }
            )
    # Each nonempty region contributes one root element with no parent.
    expected_parents = counts.get("element", 0) - counts.get("region", 0)
    expected_sources = {"element": expected_parents} if expected_parents else {}
    parent = features.get("parent", {})
    if (
        (parent and parent.get("kind") != "edge")
        or parent.get("sources", {}) != expected_sources
        or set(parent.get("targets", {})) != set(expected_sources)
    ):
        findings.append(
            {
                "feature": "parent",
                "expected_endpoint": "element",
                "expected_sources": expected_sources,
                "sources": parent.get("sources", {}),
                "targets": parent.get("targets", {}),
            }
        )
    return Doc4cfVerdict(
        schema_version="1.0",
        passed=not findings,
        source_sha256=inventory["source"]["content_sha256"],
        findings=findings,
    )


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "operation",
        choices=("inventory", "validate-tei", "site", "markdown", "analyze"),
    )
    parser.add_argument(
        "source", type=Path, help="Directory containing source .tf files"
    )
    parser.add_argument(
        "output", type=Path, help="New directory for exported artifacts"
    )
    parser.add_argument("--model", help="Explicitly enable upstream AI enrichment")
    parser.add_argument("--provider", choices=sorted(PROVIDERS))
    parser.add_argument("--cache", type=Path, help="Private model response cache")
    parser.add_argument(
        "--context-dir", type=Path, help="Import a previously analyzed context"
    )
    parser.add_argument(
        "--targeted-evidence",
        action="store_true",
        help="Use local evidence selection during model-assisted descriptions",
    )
    parser.add_argument(
        "--describe-features", help="Comma-separated feature names for enrichment"
    )
    parser.add_argument(
        "--dataset-instructions", type=Path, help="Instructions for context analysis"
    )
    parser.add_argument(
        "--overview-notes", type=Path, help="Editor-supplied overview Markdown"
    )
    args = parser.parse_args()
    if args.context_dir and args.operation not in ("site", "markdown"):
        parser.error("--context-dir is only used by site and markdown")
    if args.dataset_instructions and args.operation != "analyze":
        parser.error("--dataset-instructions requires analyze")
    if args.overview_notes and args.operation not in ("site", "markdown"):
        parser.error("--overview-notes requires site or markdown")
    if (args.describe_features or args.targeted_evidence) and (
        not args.model or args.operation not in ("site", "markdown")
    ):
        parser.error(
            "feature enrichment requires site or markdown and an explicit model"
        )
    if args.targeted_evidence and not args.context_dir:
        parser.error("--targeted-evidence requires --context-dir")
    if args.operation == "analyze" and not args.model:
        parser.error("analyze requires an explicit model")
    if (args.provider or args.cache) and not args.model:
        parser.error("--provider and --cache require --model")
    if args.model and args.operation in ("inventory", "validate-tei"):
        parser.error("inventory and validate-tei are offline operations")
    source, output = args.source.resolve(), args.output.resolve()
    if output.exists() or output.is_relative_to(source):
        parser.error("output must be a new directory outside the source")
    if not all((source / name).is_file() for name in ("otype.tf", "oslots.tf")):
        parser.error("source must contain otype.tf and oslots.tf")
    output.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=output.parent) as work:
        stage = Path(work) / "input" / "tf"
        stage.mkdir(parents=True)
        for path in source.glob("*.tf"):
            if path.is_symlink() or not path.is_file():
                parser.error(f"expected a regular feature file: {path.name}")
            shutil.copyfile(path, stage / path.name)
        result = Path(work) / "result"
        result.mkdir()
        command = [sys.executable, "-m", "doc4cf", str(stage)]
        inventory_path = result / "inventory.json"
        if args.operation in ("inventory", "validate-tei"):
            command += ["--export-inventory", str(inventory_path)]
        elif args.operation == "analyze":
            command += ["--analyze-context", str(result)]
        else:
            command.append(str(result))
            if args.operation == "markdown":
                command.append("--markdown")
        if args.model:
            command += [
                "--model",
                args.model,
                "--cache",
                str(args.cache.resolve() if args.cache else Path(work) / "cache"),
            ]
            if args.provider:
                command += ["--provider", args.provider]
        if args.context_dir:
            command += [
                "--context-dir",
                str(args.context_dir.resolve()),
                "--context-pages",
            ]
        if args.targeted_evidence:
            command.append("--targeted-evidence")
        if args.describe_features:
            command += ["--describe-features", args.describe_features]
        if args.dataset_instructions:
            command += [
                "--dataset-instructions",
                str(args.dataset_instructions.resolve()),
            ]
        if args.overview_notes:
            command += ["--overview-notes", str(args.overview_notes.resolve())]
        subprocess.run(command, check=True, cwd=work)
        passed = True
        if args.operation in ("inventory", "validate-tei"):
            inventory = json.loads(inventory_path.read_text())
            if args.operation == "validate-tei":
                verdict = tei_verdict(inventory)
                (result / "verdict.json").write_text(
                    verdict.model_dump_json(indent=2) + "\n"
                )
                passed = verdict.passed
            else:
                validate_inventory(inventory)
        result.rename(output)
    return 0 if passed else 1
