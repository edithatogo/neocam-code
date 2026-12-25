"""Qualify advisory inventory boundaries without network or scanner execution."""

import hashlib
import importlib.metadata
import importlib.util
import json
import shutil
import subprocess  # ruff: ignore[suspicious-subprocess-import] -- replace the read-only Git inventory in offline tests
import sys
from pathlib import Path
from typing import TYPE_CHECKING, Protocol, cast

import pytest
import yaml

from quality.assurance import input_fingerprint
from tools.security import check, qodana

if TYPE_CHECKING:
    from collections.abc import Callable

RULE_IDS = (*tuple(f"python_fixture_{index:03d}" for index in range(67)), qodana.TRANSFORM_RULE)
RULE_IDS_DIGEST = hashlib.sha256("\n".join(sorted(RULE_IDS)).encode()).hexdigest()
RAW_MARKER = "private-finding-must-not-appear-in-receipt"


class ProjectedScan(Protocol):
    """Describe keyword-only inventory arguments at the dynamic scanner boundary."""

    def __call__(
        self, rules: Path, targets: list[str], report: Path, *, expected_count: int, expected_digest: str
    ) -> dict[str, object]:
        """Return a projected native report bound to the specified inventory."""
        ...


VERIFY_BUNDLE = cast(
    "Callable[[Path, dict[str, object]], tuple[bytes, dict[str, object]]]", vars(qodana)["verify_bundle"]
)
QUALIFY_REPORT = cast(
    "Callable[[dict[str, object], dict[str, object], dict[str, str], str], dict[str, object]]",
    vars(qodana)["qualify_report"],
)
LEGACY_SCAN = cast("Callable[[Path, list[str], Path], dict[str, object]]", vars(check)["semgrep"])
PROJECTED_SCAN = cast("ProjectedScan", vars(check)["projected_scan"])
NORMALIZE_RULE = cast("Callable[[bytes, dict[str, object], dict[str, object]], bytes]", vars(qodana)["normalize_rule"])
EXECUTE = cast("Callable[[list[str], Path], dict[str, object]]", vars(check)["execute"])


def resolve_git(_name: str) -> str:
    return "/qualified/git"


def no_importable_module(_name: str) -> None:
    return None


def one_source_listing(_command: list[str], *, cwd: Path, timeout: int) -> bytes:
    assert cwd.is_dir()
    assert timeout == 30
    return b"sample.py\0"


def source_record(name: str, raw: bytes) -> dict[str, object]:
    return {
        "path": name,
        "sha256": hashlib.sha256(raw).hexdigest(),
        # Opaque fixture provenance; exact file bytes are bound by SHA-256.
        "git_blob_sha1": "0" * 40,
    }


@pytest.fixture
def bundle(tmp_path: Path) -> tuple[Path, dict[str, object]]:
    """Build benign local rules under a deliberately test-specific trust anchor.

    Returns:
        tuple[Path, dict[str, object]]: The fixture bundle and its test-only lock.
    """
    directory = tmp_path / "bundle"
    (directory / "python").mkdir(parents=True)
    lock = cast("dict[str, object]", json.loads(qodana.LOCK.read_text(encoding="utf-8")))
    transform = cast("list[dict[str, object]]", lock["compatibility_transforms"])[0]
    rules: list[dict[str, object]] = []
    records: list[dict[str, object]] = []
    for index, identifier in enumerate(RULE_IDS):
        rule: dict[str, object] = {
            "id": identifier,
            "languages": ["python"],
            "severity": "WARNING",
            "message": "Benign inventory fixture",
            "pattern": "print(...)",
        }
        name = f"python/fixture-{index:03d}.yml"
        raw = qodana.LICENSE_HEADER + b"\n" + yaml.safe_dump({"rules": [rule]}, sort_keys=False).encode()
        if identifier == qodana.TRANSFORM_RULE:
            name = qodana.TRANSFORM_PATH
            before, after = cast("str", transform["before"]), cast("str", transform["after"])
            raw = (
                qodana.LICENSE_HEADER
                + b"\nrules:\n"
                + f'  - id: "{identifier}"\n    languages: [python]\n'.encode()
                + b"    message: Benign selector structure fixture\n"
                + before.encode()
                + b"    severity: WARNING\n"
            )
            derived = raw.replace(before.encode(), after.encode(), 1)
            transform["original_sha256"] = hashlib.sha256(raw).hexdigest()
            transform["original_git_blob_sha1"] = "0" * 40
            transform["derived_sha256"] = hashlib.sha256(derived).hexdigest()
            transform["derived_git_blob_sha1"] = "0" * 40
            rules.insert(0, cast("dict[str, list[dict[str, object]]]", yaml.safe_load(derived))["rules"][0])
        else:
            rules.append(rule)
        (directory / name).parent.mkdir(parents=True, exist_ok=True)
        _ = (directory / name).write_bytes(raw)
        records.append({
            **source_record(name, raw),
            **{key: rule[key] for key in ("id", "languages", "severity")},
            "license": "MIT",
            "copyright": "GitLab Inc.",
        })
    licence = b"Benign test fixture licence text.\n"
    _ = (directory / "LICENSE").write_bytes(licence)
    manifest = {
        "schema_version": 1,
        **cast("dict[str, object]", lock["source"]),
        "scope": "python",
        "mode": "supplemental-advisory",
        "license": source_record("LICENSE", licence),
        "rules": records,
    }
    raw_manifest = json.dumps(manifest, sort_keys=True).encode()
    _ = (directory / "manifest.json").write_bytes(raw_manifest)
    lock["manifest_sha256"] = hashlib.sha256(raw_manifest).hexdigest()
    lock["compiled_rules_sha256"] = hashlib.sha256(
        yaml.safe_dump({"rules": rules}, sort_keys=False).encode()
    ).hexdigest()
    lock["rule_ids_sha256"] = RULE_IDS_DIGEST
    return directory, lock


def test_bundle_retains_original_bytes_and_ids(bundle: tuple[Path, dict[str, object]]) -> None:
    directory, lock = bundle
    before = {path: path.read_bytes() for path in directory.rglob("*") if path.is_file()}
    compiled = VERIFY_BUNDLE(directory, lock)[0]
    document = cast("dict[str, list[dict[str, object]]]", yaml.safe_load(compiled))
    assert [record["id"] for record in document["rules"]] == [qodana.TRANSFORM_RULE, *RULE_IDS[:-1]]
    assert hashlib.sha256(compiled).hexdigest() == lock["compiled_rules_sha256"]
    assert {path: path.read_bytes() for path in before} == before


def test_selector_derivative_preserves_both_branches_and_outer_filters(
    bundle: tuple[Path, dict[str, object]],
) -> None:
    directory, lock = bundle
    transform = cast("list[dict[str, object]]", lock["compatibility_transforms"])[0]
    path = directory / qodana.TRANSFORM_PATH
    raw = path.read_bytes()
    record = {**source_record(qodana.TRANSFORM_PATH, raw), "id": qodana.TRANSFORM_RULE}
    derivative = NORMALIZE_RULE(raw, record, transform)
    before = cast("dict[str, list[dict[str, object]]]", yaml.safe_load(raw))["rules"][0]
    after = cast("dict[str, list[dict[str, object]]]", yaml.safe_load(derivative))["rules"][0]
    old_patterns = cast("list[dict[str, object]]", before["patterns"])
    new_patterns = cast("list[dict[str, object]]", after["patterns"])
    old_branches = cast("list[dict[str, object]]", old_patterns[0]["pattern-either"])
    branches = cast("list[dict[str, object]]", new_patterns[0]["pattern-either"])
    selector = cast("dict[str, str]", before["metavariable-regex"])
    assert len(branches) == 2
    assert branches[0] == {
        "patterns": [
            old_branches[0],
            {
                "metavariable-regex": {"metavariable": "$X", "regex": selector["X"]},
            },
        ]
    }
    assert branches[1] == old_branches[1]
    assert new_patterns[1:] == old_patterns[1:]
    assert "metavariable-regex" not in after
    assert hashlib.sha256(derivative).hexdigest() == transform["derived_sha256"]
    assert path.read_bytes() == raw


@pytest.mark.parametrize("mutation", ["missing", "unknown", "count", "before", "after", "derived", "original"])
def test_selector_transform_tampering_cannot_pass(bundle: tuple[Path, dict[str, object]], mutation: str) -> None:
    directory, lock = bundle
    transform = cast("list[dict[str, object]]", lock["compatibility_transforms"])[0]
    if mutation == "missing":
        lock["compatibility_transforms"] = []
    else:
        values: dict[str, tuple[str, object]] = {
            "unknown": ("name", "unknown-transform"),
            "count": ("occurrences", True),
            "before": ("before", "absent selector block\n"),
            "after": ("after", cast("str", transform["after"]).replace("metavariable: $X", "metavariable: $OTHER")),
            "derived": ("derived_sha256", "0" * 64),
            "original": ("original_sha256", "0" * 64),
        }
        field, value = values[mutation]
        transform[field] = value
    with pytest.raises(RuntimeError):
        _ = VERIFY_BUNDLE(directory, lock)


@pytest.mark.parametrize("name", ["python/fixture-000.yml", "LICENSE", "manifest.json"])
def test_tampered_bundle_bytes_fail(bundle: tuple[Path, dict[str, object]], name: str) -> None:
    directory, lock = bundle
    path = directory / name
    _ = path.write_bytes(path.read_bytes() + b"\n")
    with pytest.raises(RuntimeError, match="differs"):
        _ = VERIFY_BUNDLE(directory, lock)


@pytest.mark.parametrize("mutation", ["extra", "missing", "symlink"])
def test_bundle_inventory_gaps_fail(bundle: tuple[Path, dict[str, object]], mutation: str) -> None:
    directory, lock = bundle
    original = directory / "python/fixture-000.yml"
    if mutation == "extra":
        _ = (directory / "python/unlisted.yml").write_bytes(original.read_bytes())
    elif mutation == "missing":
        original.unlink()
    else:
        (directory / "python/linked.yml").symlink_to(original)
    with pytest.raises(RuntimeError, match=r"manifest|Symlink"):
        _ = VERIFY_BUNDLE(directory, lock)


@pytest.mark.parametrize(("field", "value"), [("id", "changed"), ("languages", ["javascript"]), ("license", "other")])
def test_manifest_cannot_relabel_original_rules(
    bundle: tuple[Path, dict[str, object]], field: str, value: object
) -> None:
    directory, lock = bundle
    manifest = cast("dict[str, object]", json.loads((directory / "manifest.json").read_bytes()))
    records = cast("list[dict[str, object]]", manifest["rules"])
    records[0][field] = value
    raw = json.dumps(manifest).encode()
    _ = (directory / "manifest.json").write_bytes(raw)
    lock["manifest_sha256"] = hashlib.sha256(raw).hexdigest()
    with pytest.raises(RuntimeError, match=r"identity|metadata"):
        _ = VERIFY_BUNDLE(directory, lock)


@pytest.mark.parametrize("name", ["../outside.py", "/outside.py", "inside/../outside.py", "./source.py"])
def test_source_paths_cannot_escape_or_change_spelling(tmp_path: Path, name: str) -> None:
    with pytest.raises(RuntimeError, match="Noncanonical"):
        _ = qodana.regular_file(tmp_path, name)


def test_source_inventory_includes_ignored_python_and_stubs(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in ("source.py", "ignored.py", "types.pyi", "notes.md"):
        _ = (tmp_path / name).write_text("value: int = 1\n", encoding="utf-8")
    listing = b"source.py\0ignored.py\0types.pyi\0notes.md\0"
    observed: list[list[str]] = []

    def git_files(command: list[str], *, cwd: Path, timeout: int) -> bytes:
        assert cwd == tmp_path
        assert timeout == 30
        observed.append(command)
        return listing

    monkeypatch.setattr(shutil, "which", resolve_git)
    monkeypatch.setattr(subprocess, "check_output", git_files)
    assert set(qodana.source_inventory(tmp_path)) == {"source.py", "ignored.py", "types.pyi"}
    assert observed == [["/qualified/git", "--literal-pathspecs", "ls-files", "--cached", "-z", "--", "."]]
    (tmp_path / "source.py").unlink()
    (tmp_path / "source.py").symlink_to(tmp_path / "ignored.py")
    with pytest.raises(RuntimeError, match="Symlinks"):
        _ = qodana.source_inventory(tmp_path)


def native_report(root: Path) -> dict[str, object]:
    rendered, edits = check.project_source(root / "sample.py")
    return {
        "version": "1.33.1",
        "engine_requested": "OSS",
        "errors": [],
        "skipped_rules": [],
        "rules_by_engine": [[identifier, "OSS"] for identifier in RULE_IDS],
        "paths": {"scanned": ["sample.py"]},
        "results": [
            {
                "check_id": RULE_IDS[0],
                "path": "sample.py",
                "extra": {"is_ignored": False, "engine_kind": "OSS", "message": RAW_MARKER},
            }
        ],
        "source_projection": [
            {
                "path": "sample.py",
                "scan_sha256": hashlib.sha256(rendered.encode()).hexdigest(),
                "syntax_edits": edits,
            }
        ],
    }


@pytest.mark.parametrize(
    ("location", "value", "message"),
    [
        (("version",), "other", "engine identity"),
        (("rules_by_engine",), [[identifier, "OSS"] for identifier in RULE_IDS[:-1]], "rule inventory"),
        (("rules_by_engine",), [[RULE_IDS[0], "OSS"] for _ in RULE_IDS], "rule inventory"),
        (("rules_by_engine",), [[identifier, "other"] for identifier in RULE_IDS], "rule inventory"),
        (("errors",), None, "incomplete analysis"),
        (("errors",), [{"type": "PartialParsing"}], "incomplete analysis"),
        (("skipped_rules",), [RULE_IDS[0]], "incomplete analysis"),
        (("paths", "scanned"), [], "coverage"),
        (("paths", "scanned"), ["sample.py", "sample.py"], "coverage"),
        (("paths", "skipped"), ["sample.py"], "coverage"),
        (("results",), [{"check_id": "unknown", "path": "sample.py"}], "finding identity"),
        (("results",), [{"check_id": RULE_IDS[0], "path": "outside.py"}], "finding identity"),
        (("results",), [{"check_id": RULE_IDS[0], "path": "sample.py", "extra": {"is_ignored": True}}], "suppression"),
        (("source_projection",), [], "projection inventory"),
    ],
)
def test_incomplete_or_substituted_native_receipts_fail(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, location: tuple[str, ...], value: object, message: str
) -> None:
    _ = (tmp_path / "sample.py").write_text("lazy import json\nvalue = json.loads('{}')\n", encoding="utf-8")
    monkeypatch.setattr(qodana, "ROOT", tmp_path)
    report = native_report(tmp_path)
    target = report
    for key in location[:-1]:
        target = cast("dict[str, object]", target[key])
    target[location[-1]] = value
    manifest: dict[str, object] = {"rules": [{"id": identifier, "severity": "WARNING"} for identifier in RULE_IDS]}
    sources = {"sample.py": hashlib.sha256((tmp_path / "sample.py").read_bytes()).hexdigest()}
    with pytest.raises(RuntimeError, match=message):
        _ = QUALIFY_REPORT(report, manifest, sources, "1.33.1")


@pytest.mark.parametrize("changed_input", ["none", "source", "lock"])
def test_advisories_are_aggregate_and_raw_reports_are_removed_on_every_exit(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, bundle: tuple[Path, dict[str, object]], changed_input: str
) -> None:
    directory, lock = bundle
    repository = tmp_path / "repository"
    repository.mkdir()
    source = repository / "sample.py"
    _ = source.write_text("lazy import json\nvalue = json.loads('{}')\n", encoding="utf-8")
    lock_path = tmp_path / "qodana-lock.json"
    _ = lock_path.write_text(json.dumps(lock), encoding="utf-8")
    native = tmp_path / "native-core"
    _ = native.write_bytes(b"non-executable test double")
    raw_directories: list[Path] = []

    def toolchain(rules: Path, *, expected_digest: str) -> dict[str, str]:
        assert expected_digest == lock["compiled_rules_sha256"]
        check.verify_rule_bytes(rules, expected_digest)
        return {"opengrep-core": "1.33.1", "pyyaml": "6.0.3"}

    def scanner(
        rules: Path, targets: list[str], report: Path, *, expected_count: int, expected_digest: str
    ) -> dict[str, object]:
        assert targets == ["sample.py"]
        assert expected_count == 68
        assert expected_digest == RULE_IDS_DIGEST
        assert rules.is_file()
        result = native_report(repository)
        raw_directories.append(report.parent)
        _ = report.write_text(json.dumps(result), encoding="utf-8")
        _ = report.with_suffix(".log").write_text(RAW_MARKER, encoding="utf-8")
        if changed_input == "source":
            _ = source.write_text("value = 2\n", encoding="utf-8")
        elif changed_input == "lock":
            _ = lock_path.write_bytes(lock_path.read_bytes() + b"\n")
        return result

    monkeypatch.setattr(qodana, "ROOT", repository)
    monkeypatch.setattr(qodana, "LOCK", lock_path)
    monkeypatch.chdir(repository)
    monkeypatch.delenv("SEMGREP_APP_TOKEN", raising=False)
    monkeypatch.delenv("OPENGREP_APP_TOKEN", raising=False)
    monkeypatch.setenv("SEMGREP_ENABLE_VERSION_CHECK", "0")
    monkeypatch.setenv("SEMGREP_SEND_METRICS", "off")
    monkeypatch.setattr(shutil, "which", resolve_git)
    monkeypatch.setattr(subprocess, "check_output", one_source_listing)
    monkeypatch.setattr(check, "verify_toolchain", toolchain)
    monkeypatch.setattr(check, "projected_scan", scanner)
    monkeypatch.setattr(qodana, "engine_path", lambda: native)
    if changed_input != "none":
        with pytest.raises(RuntimeError, match="changed during analysis"):
            _ = qodana.scan(directory)
    else:
        receipt = qodana.scan(directory)
        assert {
            key: receipt[key] for key in ("qualification", "advisory_findings", "advisory_findings_by_severity")
        } == {
            "qualification": "passed",
            "advisory_findings": 1,
            "advisory_findings_by_severity": {"WARNING": 1},
        }
        assert receipt["source_unchanged"] is True
        assert receipt["raw_reports_retained"] is False
        assert RAW_MARKER not in json.dumps(receipt)
        assert "sample.py" not in json.dumps(receipt)
    assert raw_directories
    assert all(not path.exists() for path in raw_directories)


def test_legacy_semgrep_wrapper_keeps_its_original_inventory(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    def scanner(
        rules: Path, targets: list[str], report: Path, *, expected_count: int, expected_digest: str
    ) -> dict[str, object]:
        assert rules == tmp_path / "rules.yaml"
        assert targets == ["original.py"]
        assert report == tmp_path / "native.json"
        assert expected_count == 378
        assert expected_digest == "6d72ff5fe0f4028948ce6d30971c14aa85c267408ffa8d01f88be6f5a8bea185"
        return {"legacy": True}

    monkeypatch.setattr(check, "projected_scan", scanner)
    assert LEGACY_SCAN(tmp_path / "rules.yaml", ["original.py"], tmp_path / "native.json") == {"legacy": True}


@pytest.mark.parametrize("omit_rule", [False, True])
def test_shared_scan_preserves_projection_and_rejects_missing_rules(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, *, omit_rule: bool
) -> None:
    source = tmp_path / "source.py"
    original = "lazy import json\nvalue = json.loads('{}')\n"
    _ = source.write_text(original, encoding="utf-8")
    projected_paths: list[Path] = []

    def native(command: list[str], _report: Path) -> dict[str, object]:
        specification = Path(command[command.index("-targets") + 1])
        payload = cast("list[tuple[str, dict[str, object]]]", json.loads(specification.read_text(encoding="utf-8")))
        projected = Path(cast("str", payload[0][1]["path"]))
        projected_paths.append(projected)
        assert projected.read_text(encoding="utf-8") == original.removeprefix("lazy ")
        assert {record["analyzer"] for _, record in payload} == {"python", "generic", "regex"}
        return {
            "rules_by_engine": [] if omit_rule else [["qualified", "OSS"]],
            "skipped_rules": [],
            "paths": {"scanned": [str(projected)]},
            "results": [],
        }

    monkeypatch.setattr(check, "engine_path", lambda: tmp_path / "native")
    monkeypatch.setattr(check, "execute", native)
    arguments = (tmp_path / "rules.yaml", [str(source)], tmp_path / "report.json")
    expected = hashlib.sha256(b"qualified").hexdigest()
    if omit_rule:
        with pytest.raises(RuntimeError, match="rule inventory"):
            _ = PROJECTED_SCAN(*arguments, expected_count=1, expected_digest=expected)
    else:
        report = PROJECTED_SCAN(*arguments, expected_count=1, expected_digest=expected)
        assert report["paths"] == {"scanned": [str(source)]}
    assert source.read_text(encoding="utf-8") == original
    assert projected_paths
    assert all(not path.exists() for path in projected_paths)


def test_legacy_toolchain_default_preserves_its_original_digest(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    observed: list[str] = []
    versions = {"bandit": "1.9.4", "pyyaml": "6.0.3"}

    def record_digest(_rules: Path, expected: str) -> None:
        observed.append(expected)

    monkeypatch.setattr(importlib.metadata, "version", versions.__getitem__)
    monkeypatch.setattr(importlib.util, "find_spec", no_importable_module)
    monkeypatch.setattr(check, "engine_path", lambda: tmp_path / "native")
    monkeypatch.setattr(check, "verify_rule_bytes", record_digest)
    _ = check.verify_toolchain(tmp_path / "rules.yaml")
    assert observed == ["90bee1056095bc554876652f51e13b7e3cecb848d5aa87e11c1095026675ae28"]


def test_complete_native_json_cannot_conceal_an_ignored_field_warning(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    _ = (tmp_path / "sample.py").write_text("value = 1\n", encoding="utf-8")

    def scanner(command: list[str], **kwargs: object) -> subprocess.CompletedProcess[str]:
        assert kwargs == {"capture_output": True, "text": True, "check": False}
        return subprocess.CompletedProcess(
            command,
            0,
            stdout=json.dumps(native_report(tmp_path)),
            stderr="[00.09][WARNING]: Skipping unknown field 'metavariable-regex'\n",
        )

    monkeypatch.setattr(check, "engine_path", lambda: tmp_path / "native")
    monkeypatch.setattr(subprocess, "run", scanner)
    with pytest.raises(RuntimeError, match="incomplete analysis"):
        _ = EXECUTE([str(tmp_path / "native"), "-json_nodots"], tmp_path / "native.json")


@pytest.mark.parametrize("digest", ["", "0" * 63, "G" * 64, "0" * 65])
def test_explicit_toolchain_digest_must_be_sha256(tmp_path: Path, digest: str) -> None:
    with pytest.raises(RuntimeError, match="lowercase SHA-256"):
        _ = check.verify_toolchain(tmp_path / "rules.yaml", expected_digest=digest)


@pytest.mark.parametrize("token", ["SEMGREP_APP_TOKEN", "OPENGREP_APP_TOKEN"])
def test_scanner_tokens_fail_before_analysis(monkeypatch: pytest.MonkeyPatch, token: str) -> None:
    monkeypatch.setenv(token, "synthetic-test-value")
    with pytest.raises(RuntimeError, match="cloud tokens"):
        qodana.verify_runtime()


def test_unqualified_python_patch_fails(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(sys, "version_info", (3, 15, 2))
    with pytest.raises(RuntimeError, match=r"CPython 3\.15\.1"):
        qodana.verify_runtime()


@pytest.mark.parametrize("name", ["qodana.py", "qodana-lock.json"])
def test_qodana_policy_inputs_change_assurance_fingerprint(tmp_path: Path, name: str) -> None:
    directory = tmp_path / "tools/security"
    directory.mkdir(parents=True)
    source = directory / name
    _ = source.write_text("original\n", encoding="utf-8")
    before = input_fingerprint(tmp_path)
    _ = source.write_text("changed\n", encoding="utf-8")
    assert input_fingerprint(tmp_path) != before


def test_security_environment_is_outside_assurance_fingerprint(tmp_path: Path) -> None:
    before = input_fingerprint(tmp_path)
    directory = tmp_path / "tools/security/.venv"
    directory.mkdir(parents=True)
    _ = (directory / "installed.py").write_text("value = 1\n", encoding="utf-8")
    assert input_fingerprint(tmp_path) == before
