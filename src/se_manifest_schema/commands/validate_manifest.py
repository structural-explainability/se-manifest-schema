"""src/se_manifest_schema/commands/validate_manifest.py.

Validate any manifest against the schema.
Safe to run in any repo; no sync, no schema internal check.
"""

from pathlib import Path
import re
from typing import Any, Final, cast

from se_manifest_schema.check_version import line_of
from se_manifest_schema.load import find_manifest_path, load_manifest, load_schema
from se_manifest_schema.types.manifest_schema import ManifestSchemaData
from se_manifest_schema.validate_contract import validate_tag
from se_manifest_schema.validate_manifest import validate_manifest

__all__ = ["run"]

MANIFEST_FILE_NAME: Final[str] = "SE_MANIFEST.toml"

_SCHEMA_VERSION_LINE = re.compile(r"^\s*schema_version\s*=")


def _schema_version_warning(
    manifest: dict[str, Any], current: str, path: Path | None
) -> str | None:
    """Return a warning if the manifest does not use the current schema version."""
    declared = manifest.get("schema_version")
    # WHY: A missing or non-text version is already reported as an error.
    if not isinstance(declared, str) or declared == current:
        return None
    target = path if path is not None else find_manifest_path()
    name = target.as_posix()
    return (
        f"{name}:{line_of(target, _SCHEMA_VERSION_LINE)}: "
        f"schema_version is {declared}, but this tool uses schema {current}.\n"
        f'  Fix: set schema_version = "{current}". If {declared} is newer, '
        "run the current tool with `uvx se-manifest-schema@latest`."
    )


def run(
    *,
    path: Path | None = None,
    strict: bool = False,
    require_tag: bool = False,
) -> int:
    """Validate a manifest file against the schema.

    Args:
        path: Path to manifest file. Defaults to ./SE_MANIFEST.toml.
        strict: Treat warnings as errors, including an out-of-date schema_version.
        require_tag: Require CITATION.cff version to match current git tag.

    Returns:
        0 on success, 1 on failure.
    """
    errors: list[str] = []
    warnings: list[str] = []

    try:
        manifest = load_manifest(path)
        schema = load_schema()
    except FileNotFoundError as e:
        print(f"ERROR: {e}")
        return 1

    manifest_label = str(path) if path else MANIFEST_FILE_NAME
    print(f"[validate] {manifest_label}")

    if require_tag:
        errors.extend(validate_tag(manifest))

    errors.extend(validate_manifest(manifest, cast(ManifestSchemaData, schema)))

    schema_version = schema["meta"]["version"]
    if warning := _schema_version_warning(manifest, schema_version, path):
        warnings.append(warning)

    for e in errors:
        print(f"ERROR: {e}")
    for w in warnings:
        # WHY: Strict mode fails on warnings, so it reports them as errors.
        print(f"{'ERROR' if strict else 'WARNING'}: {w}")

    if errors:
        return 1
    if strict and warnings:
        return 1

    print(f"Manifest validation passed using schema version {schema_version}.")
    return 0
