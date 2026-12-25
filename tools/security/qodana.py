# ruff: ignore[implicit-namespace-package] -- standalone security-tool entrypoint
"""Run the pinned Qodana Python supplement with aggregate-only receipts."""

import argparse
import hashlib
import json
import operator
import os
import platform
import shutil
import subprocess  # ruff: ignore[suspicious-subprocess-import] -- resolved Git executable and fixed read-only inventory command
import sys
import tempfile
from collections import Counter
from pathlib import Path, PurePosixPath

import yaml

from tools.security import check
from tools.security.install_engine import engine_path

ROOT = Path(__file__).resolve().parents[2]
LOCK = Path(__file__).with_name("qodana-lock.json")
PYTHON_VERSION = (3, 15, 1)
RULE_COUNT = 68
ENGINE_RULE_FIELDS = 2
MAX_TARGETS = 10_000
MAX_LISTING_BYTES = 8 * 1024 * 1024
LICENSE_HEADER = b"# License: MIT (c) GitLab Inc."
TRANSFORM_NAME = "python-wildcard-call-selector"
TRANSFORM_RULE = "python_exec_rule-linux-command-wildcard-injection"
TRANSFORM_PATH = "python/exec/rule-linux-command-wildcard-injection.yml"
PROJECTION_CONTRACT = (
    "The existing AST-checked lazy-import, simple-alias, unbounded-generic and exception-tuple "
    "projection retains statements and expressions. Bounds, defaults and generic aliases fail closed. "
    "This establishes the declared normalized AST contract, not deferred evaluation equivalence."
)


def regular_file(root: Path, name: str) -> Path:
    """Resolve a canonical regular file without following any relative symlink.

    Returns:
        Path: The checked file inside the declared directory.

    Raises:
        RuntimeError: A path is noncanonical, missing, linked or outside its root.
    """
    relative = PurePosixPath(name)
    if not name or relative.is_absolute() or ".." in relative.parts or str(relative) != name:
        message = "Noncanonical Qodana bundle or source path"
        raise RuntimeError(message)
    if root.absolute() != root.resolve() or any(
        root.joinpath(*relative.parts[:depth]).is_symlink() for depth in range(1, len(relative.parts) + 1)
    ):
        message = "Symlinks are outside the qualified Qodana source boundary"
        raise RuntimeError(message)
    target = root.joinpath(*relative.parts)
    if not target.is_file() or not target.resolve().is_relative_to(root.resolve()):
        message = "Missing regular file inside the qualified Qodana source boundary"
        raise RuntimeError(message)
    return target


def verify_record(bundle: Path, record: dict) -> bytes:
    """Verify original file bytes against SHA-256 in the pinned manifest.

    Returns:
        bytes: The exact verified upstream bytes.

    Raises:
        RuntimeError: The source or licence SHA-256 identity differs.
    """
    raw = regular_file(bundle, record["path"]).read_bytes()
    if hashlib.sha256(raw).hexdigest() != record["sha256"]:
        message = "Qodana source or licence digest differs"
        raise RuntimeError(message)
    return raw


def normalize_rule(raw: bytes, record: dict, transform: dict) -> bytes:
    """Apply the single recorded selector repair to verified temporary bytes.

    Returns:
        bytes: The exact derivative bound by the local lock.

    Raises:
        RuntimeError: The original identity, replacement or derived digest differs.
    """
    if (transform["name"], transform["rule_id"], transform["path"]) != (
        TRANSFORM_NAME,
        TRANSFORM_RULE,
        TRANSFORM_PATH,
    ) or (record["id"], record["path"]) != (TRANSFORM_RULE, TRANSFORM_PATH):
        message = "Unqualified Qodana selector transformation"
        raise RuntimeError(message)
    if (
        transform["original_sha256"] != record["sha256"]
        or hashlib.sha256(raw).hexdigest() != transform["original_sha256"]
        or transform["original_git_blob_sha1"] != record["git_blob_sha1"]
        or type(transform["occurrences"]) is not int
        or transform["occurrences"] != 1
    ):
        message = "Qodana selector transformation is not bound to its original bytes"
        raise RuntimeError(message)
    before, after = transform["before"], transform["after"]
    if not isinstance(before, str) or not before or not isinstance(after, str) or not after:
        message = "Qodana selector transformation has an invalid replacement"
        raise RuntimeError(message)
    if raw.count(before.encode()) != 1:
        message = "Qodana selector transformation requires exactly one original block"
        raise RuntimeError(message)
    derived = raw.replace(before.encode(), after.encode(), 1)
    if hashlib.sha256(derived).hexdigest() != transform["derived_sha256"]:
        message = "Qodana selector derivative differs from its qualified digest"
        raise RuntimeError(message)
    return derived


def parse_rule(bundle: Path, record: dict, *, transform: dict | None = None) -> dict:
    """Require the original Python identity, severity and licence declaration.

    Returns:
        dict: One original or explicitly normalized rule for deterministic serialization.

    Raises:
        RuntimeError: The declared rule metadata or original YAML differs.
    """
    if not record["path"].startswith("python/") or PurePosixPath(record["path"]).suffix not in {".yml", ".yaml"}:
        message = "Unqualified Qodana Python rule path"
        raise RuntimeError(message)
    if (
        record["languages"] != ["python"]
        or record["license"] != "MIT"
        or record["copyright"] != "GitLab Inc."
        or record["severity"] not in {"INFO", "WARNING", "ERROR"}
    ):
        message = "Unqualified Qodana Python rule metadata"
        raise RuntimeError(message)
    raw = verify_record(bundle, record)
    if LICENSE_HEADER not in raw.splitlines():
        message = "Qodana original licence declaration differs"
        raise RuntimeError(message)
    if transform is not None:
        raw = normalize_rule(raw, record, transform)
    document = yaml.safe_load(raw)
    if (
        not isinstance(document, dict)
        or set(document) != {"rules"}
        or not isinstance(document["rules"], list)
        or len(document["rules"]) != 1
        or not isinstance(document["rules"][0], dict)
    ):
        message = "Qodana YAML or licence declaration differs"
        raise RuntimeError(message)
    rule = document["rules"][0]
    if any(rule.get(name) != record[name] for name in ("id", "languages", "severity")):
        message = "Qodana YAML identity differs from its manifest"
        raise RuntimeError(message)
    return rule


def verify_bundle(bundle: Path, lock: dict) -> tuple[bytes, dict]:
    """Verify the complete Python inventory and compile without rewriting IDs.

    Returns:
        tuple[bytes, dict]: Deterministic compiled YAML and the pinned manifest.

    Raises:
        RuntimeError: Manifest, inventory, serialization or licence verification fails.
    """
    raw = regular_file(bundle, "manifest.json").read_bytes()
    if hashlib.sha256(raw).hexdigest() != lock["manifest_sha256"]:
        message = "Qodana manifest differs from the pinned provider bundle"
        raise RuntimeError(message)
    manifest = json.loads(raw)
    if (
        manifest["schema_version"] != 1
        or any(manifest[name] != value for name, value in lock["source"].items())
        or manifest["scope"] != "python"
        or manifest["mode"] != "supplemental-advisory"
        or manifest["license"]["path"] != "LICENSE"
    ):
        message = "Qodana manifest source, scope or licence identity differs"
        raise RuntimeError(message)
    records = manifest["rules"]
    if not isinstance(records, list) or len(records) != RULE_COUNT or lock["python_rule_count"] != RULE_COUNT:
        message = "Qodana Python rule inventory is incomplete"
        raise RuntimeError(message)
    paths = {record["path"] for record in records}
    actual = set()
    for path in (bundle / "python").rglob("*"):
        if path.is_symlink():
            message = "Symlink in the Qodana rule inventory"
            raise RuntimeError(message)
        if not path.is_dir():
            actual.add(path.relative_to(bundle).as_posix())
    if actual != paths or len(paths) != RULE_COUNT:
        message = "Qodana Python files differ from the exact manifest"
        raise RuntimeError(message)
    _ = verify_record(bundle, manifest["license"])
    transforms = lock["compatibility_transforms"]
    required = {TRANSFORM_RULE} & {record["id"] for record in records}
    if (
        not isinstance(transforms, list)
        or len(transforms) != len(required)
        or any(not isinstance(item, dict) for item in transforms)
        or {item.get("rule_id") for item in transforms} != required
    ):
        message = "Qodana selector transformation inventory is missing or unqualified"
        raise RuntimeError(message)
    by_id = {item["rule_id"]: item for item in transforms}
    rules = [
        parse_rule(bundle, record, transform=by_id.get(record["id"]))
        for record in sorted(records, key=operator.itemgetter("path"))
    ]
    check.verify_rule_inventory(
        [rule["id"] for rule in rules],
        skipped=False,
        expected_count=RULE_COUNT,
        expected_digest=lock["rule_ids_sha256"],
    )
    rendered = yaml.safe_dump({"rules": rules}, sort_keys=False).encode()
    if hashlib.sha256(rendered).hexdigest() != lock["compiled_rules_sha256"]:
        message = "Deterministically compiled Qodana rules differ"
        raise RuntimeError(message)
    return rendered, manifest


def source_inventory(root: Path) -> dict[str, str]:
    """Hash every tracked regular Python source, without consulting ignore lists.

    Returns:
        dict[str, str]: Canonical repository-relative paths and exact SHA-256 values.

    Raises:
        RuntimeError: Git, path or complete inventory validation fails.
    """
    git = shutil.which("git")
    if git is None:
        message = "Git is required for the complete Qodana source inventory"
        raise RuntimeError(message)
    listing = subprocess.check_output(  # ruff: ignore[subprocess-without-shell-equals-true] -- resolved Git executable and fixed read-only arguments; no shell
        [git, "--literal-pathspecs", "ls-files", "--cached", "-z", "--", "."], cwd=root, timeout=30
    )
    if len(listing) > MAX_LISTING_BYTES:
        message = "Qodana tracked inventory exceeds its bounded input budget"
        raise RuntimeError(message)
    names = [name.decode("utf-8") for name in listing.split(b"\0") if name and name.endswith((b".py", b".pyi"))]
    if not names or len(names) > MAX_TARGETS or len(set(names)) != len(names):
        message = "Qodana tracked Python inventory is empty, duplicated or excessive"
        raise RuntimeError(message)
    return {name: hashlib.sha256(regular_file(root, name).read_bytes()).hexdigest() for name in sorted(names)}


def verify_runtime() -> None:
    """Require the qualified interpreter and prohibit scanner cloud tokens.

    Raises:
        RuntimeError: Runtime, working directory or token policy differs.
    """
    if sys.version_info[:3] != PYTHON_VERSION or platform.python_implementation() != "CPython":
        message = "Qodana security qualification requires CPython 3.15.1"
        raise RuntimeError(message)
    if yaml.__version__ != "6.0.3":
        message = "Qodana compilation requires the pinned PyYAML 6.0.3"
        raise RuntimeError(message)
    if Path.cwd().resolve() != ROOT:
        message = "Qodana qualification must run from this repository root"
        raise RuntimeError(message)
    if any(os.environ.get(name) for name in ("SEMGREP_APP_TOKEN", "OPENGREP_APP_TOKEN")):
        message = "Qodana qualification must run without scanner cloud tokens"
        raise RuntimeError(message)
    os.environ["SEMGREP_ENABLE_VERSION_CHECK"] = "0"
    os.environ["SEMGREP_SEND_METRICS"] = "off"


def verify_projection(report: dict, sources: dict[str, str]) -> dict[str, int]:
    """Bind the temporary projections back to the exact original source snapshot.

    Returns:
        dict[str, int]: Aggregate projection counts without source paths or text.

    Raises:
        RuntimeError: A projection was omitted, duplicated, substituted or changed.
    """
    projection = report.get("source_projection")
    if (
        not isinstance(projection, list)
        or len(projection) != len(sources)
        or any(not isinstance(item, dict) for item in projection)
        or {item["path"] for item in projection} != set(sources)
    ):
        message = "Qodana projection inventory differs from its source snapshot"
        raise RuntimeError(message)
    for item in projection:
        source = regular_file(ROOT, item["path"])
        rendered, edits = check.project_source(source)
        if item["scan_sha256"] != hashlib.sha256(rendered.encode()).hexdigest() or item["syntax_edits"] != edits:
            message = "Qodana projection changed during analysis"
            raise RuntimeError(message)
    return {
        "files_with_syntax_edits": sum(item["syntax_edits"] > 0 for item in projection),
        "syntax_edits": sum(item["syntax_edits"] for item in projection),
    }


def qualify_report(report: dict, manifest: dict, sources: dict[str, str], version: str) -> dict[str, object]:
    """Reject incomplete receipts and count all findings as separate advisories.

    Returns:
        dict[str, object]: Aggregate counts and the declared projection contract.

    Raises:
        RuntimeError: Engine, target, diagnostic or finding identities differ.
        TypeError: Native path or finding inventories have an invalid shape.
    """
    if not isinstance(report, dict) or report.get("version") != version or report.get("engine_requested") != "OSS":
        message = "Qodana native engine identity differs"
        raise RuntimeError(message)
    if report.get("errors") != [] or report.get("skipped_rules") != []:
        message = "Qodana scan has missing error evidence or incomplete analysis"
        raise RuntimeError(message)
    loaded = report.get("rules_by_engine")
    if not isinstance(loaded, list) or any(
        not isinstance(item, list) or len(item) != ENGINE_RULE_FIELDS for item in loaded
    ):
        message = "Qodana native rule inventory is missing or malformed"
        raise RuntimeError(message)
    check.verify_rule_inventory(
        [item[0] for item in loaded],
        skipped=any(item[1] != "OSS" for item in loaded),
        expected_count=RULE_COUNT,
        expected_digest=hashlib.sha256(
            "\n".join(sorted(record["id"] for record in manifest["rules"])).encode()
        ).hexdigest(),
    )
    paths = report.get("paths")
    if not isinstance(paths, dict):
        message = "Qodana native path inventory is missing"
        raise TypeError(message)
    scanned = paths.get("scanned")
    if (
        not isinstance(scanned, list)
        or len(scanned) != len(sources)
        or set(scanned) != set(sources)
        or paths.get("skipped", []) != []
    ):
        message = "Qodana tracked source coverage is incomplete or inconsistent"
        raise RuntimeError(message)
    results = report.get("results")
    if not isinstance(results, list):
        message = "Qodana finding inventory is missing"
        raise TypeError(message)
    expected = {record["id"]: record for record in manifest["rules"]}
    counts: Counter[str] = Counter()
    for finding in results:
        if not isinstance(finding, dict):
            message = "Qodana finding inventory contains a non-object"
            raise TypeError(message)
        if (
            finding.get("check_id") not in expected
            or finding.get("path") not in sources
            or not isinstance(finding.get("extra"), dict)
            or finding["extra"].get("is_ignored") is not False
            or finding["extra"].get("engine_kind") != "OSS"
        ):
            message = "Qodana finding identity or suppression state is outside the qualified inventory"
            raise RuntimeError(message)
        counts[expected[finding["check_id"]]["severity"]] += 1
    return {
        "targets_selected": len(sources),
        "targets_scanned": len(scanned),
        "advisory_findings": len(results),
        "advisory_findings_by_severity": dict(sorted(counts.items())),
        "scanner_errors": 0,
        "projection": {**verify_projection(report, sources), "contract": PROJECTION_CONTRACT},
    }


def scan(bundle: Path) -> dict[str, object]:
    """Run the Python supplement and discard all raw scanner material on exit.

    Returns:
        dict[str, object]: A complete aggregate receipt for this Python pass.

    Raises:
        RuntimeError: Source bytes, runtime or complete qualification cannot be established.
    """
    verify_runtime()
    lock_bytes = LOCK.read_bytes()
    lock = json.loads(lock_bytes)
    compiled, manifest = verify_bundle(bundle, lock)
    sources = source_inventory(ROOT)
    with tempfile.TemporaryDirectory(prefix="neocam-qodana-") as temporary:
        rules = Path(temporary) / "rules.yaml"
        _ = rules.write_bytes(compiled)
        versions = check.verify_toolchain(rules, expected_digest=lock["compiled_rules_sha256"])
        report = check.projected_scan(
            rules,
            sorted(sources),
            Path(temporary) / "native.json",
            expected_count=RULE_COUNT,
            expected_digest=lock["rule_ids_sha256"],
        )
        receipt = qualify_report(report, manifest, sources, versions["opengrep-core"])
        if source_inventory(ROOT) != sources:
            message = "Tracked Python sources changed during Qodana analysis"
            raise RuntimeError(message)
        check.verify_rule_bytes(rules, lock["compiled_rules_sha256"])
        if LOCK.read_bytes() != lock_bytes:
            message = "Qodana configuration changed during analysis"
            raise RuntimeError(message)
        native_digest = hashlib.sha256(engine_path().read_bytes()).hexdigest()
    return {
        "schema_version": 1,
        "qualification": "passed",
        "mode": "supplemental-advisory",
        "profile": "python",
        "source": lock["source"],
        "provider_pin": lock["provider"],
        "python": platform.python_version(),
        "tool_versions": versions,
        "manifest_sha256": lock["manifest_sha256"],
        "compiled_rules_sha256": lock["compiled_rules_sha256"],
        "compatibility_transforms": [
            {
                name: transform[name]
                for name in (
                    "name",
                    "rule_id",
                    "original_sha256",
                    "derived_sha256",
                    "original_git_blob_sha1",
                    "derived_git_blob_sha1",
                )
            }
            for transform in lock["compatibility_transforms"]
        ],
        "rules_loaded": RULE_COUNT,
        "rule_ids_sha256": lock["rule_ids_sha256"],
        "source_inventory_sha256": hashlib.sha256(
            json.dumps(sources, sort_keys=True, separators=(",", ":")).encode()
        ).hexdigest(),
        "source_unchanged": True,
        "native_engine_sha256": native_digest,
        "configuration_sha256": hashlib.sha256(lock_bytes).hexdigest(),
        "raw_reports_retained": False,
        "telemetry": False,
        "limits": [
            "This receipt covers Python source only; other languages require their own qualified pass.",
            "The recorded selector normalization changes temporary rule bytes; the original bundle is preserved.",
            "Loaded rule identities and complete targets do not establish per-rule semantic detection coverage.",
            "Findings remain advisory and require separate review; this receipt does not assert vulnerability absence.",
            "Existing native controls, Bandit and exact-source adjudication retain their separate acceptance gates.",
        ],
        **receipt,
    }


def main() -> None:
    """Print an aggregate-only receipt, or fail without exposing raw diagnostics.

    Raises:
        SystemExit: Complete qualification failed.
    """
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle", type=Path, required=True)
    args = parser.parse_args()
    try:
        receipt = scan(args.bundle)
    except RuntimeError as error:
        raise SystemExit(str(error)) from None
    except (OSError, ValueError, KeyError, TypeError, SyntaxError, subprocess.SubprocessError, yaml.YAMLError) as error:
        message = f"Qodana Python qualification failed ({type(error).__name__}); no qualified receipt"
        raise SystemExit(message) from None
    print(json.dumps(receipt, indent=2, sort_keys=True))  # ruff: ignore[print] -- the CLI emits only its aggregate receipt


if __name__ == "__main__":
    main()
