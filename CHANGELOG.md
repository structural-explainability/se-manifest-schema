# Changelog

<!-- markdownlint-disable MD024 -->

All notable changes to this project will be documented in this file.

The format is based on **[Keep a Changelog](https://keepachangelog.com/en/1.1.0/)**
and this project adheres to **[Semantic Versioning](https://semver.org/spec/v2.0.0.html)**.

---

## [Unreleased]

---

## [0.9.2] - 2026-12-24

### Changed

- `kind` in `[repository]` is optional.
  Existing values stay valid, and `schema_version` stays 0.9.0.
  `class`, dependency `kind`, and formalization `kind` are unchanged.

---

## [0.9.1] - 2026-12-24

### Changed

- `validate-manifest --strict` fails when `schema_version` in the manifest
  is not the current schema version. Without `--strict`, it warns.
  The message names the file and line, and says how to fix it.

---

## [0.9.0] - 2026-12-24

### Added

- `repo-status --root <folder>` reports what needs attention in every
  repository under a folder: versions that disagree, versions not yet tagged,
  uncommitted files, commits that differ from GitHub, and failing GitHub checks.
  It writes nothing.

### Changed

- Updated the manifest schema to 0.9.0. Its rules are the same as in 0.8.0.
- `check-version` also checks `version` in `lakefile.toml`.
- `check-version` messages name the file and line, and say how to fix it.
  On GitHub, each one links to the file in the run summary.
- `check-version --require-tag` checks the tag GitHub is releasing,
  even when the commit has more than one tag.

---

## [0.8.1] - 2026-12-24

### Changed

- `validate-manifest` names the schema version it used:
  `Manifest validation passed using schema version x.y.z.`

### Fixed

- `check-version` accepts both version styles: a `version` written in
  `pyproject.toml`, or `fallback-version` when the version comes from the git tag.
  When both are present, both must match `CITATION.cff`.
- `check-version` reports a missing version as an error message
  instead of stopping with a traceback.

---

## [0.8.0] - 2026-12-22

### Planned

- Enhance schema validation to check alphabetical ordering,
  preserving numerical layer order where applicable.
- Enforce declared repository naming patterns and required
  layer roles during manifest validation.

### Added

- Added the `explore` repository class for integrated interactive
  investigations of Structural Explainability concepts.
- Added the `se-explore-{focus}` repository naming pattern.
- Added the `explore` role group, capability profile,
  layer order, and graph entry-point designation.

### Changed

- Updated the manifest schema to 0.8.0.
- Updated the role capability map to 0.3.0.
- Extended semantic graph permissions to preserve authority
  boundaries for Explore repositories.
- Standardized alphabetical ordering of repository classes and
  role groups, preserving numerical layer order.

---

## [0.7.0] - 2026-12-20

### Added

- Added the `illuminator` repository class for interactive
  investigations of structural relationships.
- Added the `se-illuminator-{focus}` repository naming pattern.
- Added the `illuminator` role group, capability profile,
  layer order, and graph entry-point designation.

### Changed

- Updated the manifest schema to 0.7.0.
- Updated the role capability map to 0.2.0.
- Extended semantic graph permissions to preserve authority
  boundaries for illuminators.
- Supporting file update with `pup-up` for security updates, etc.

---

## [0.6.1] - 2026-12-05

### Added

- Added `se-bibliography` to `required_repo_name_patterns` list.

---

## [0.6.0] - 2026-12-05

### Added

- Updated `manifest-schema.toml` to allow new class `bibliography`.

---

## [0.5.2] - 2026-10-20

### Changed

- Updated `manifest-schema.toml` to allow new class.verification repo names like
  "se-verification-{focus}".

---

## [0.5.1] - 2026-10-08

### Changed

- Updated `manifest-schema.toml` for new `se-protocols-{domain}` repos.
- Updated to newer Python approach with `3.15` and `ty` and `prek`.
- Updated release process and gh actions.

---

## [0.5.0] - 2026-06-02

This release tightens the public `SE_MANIFEST.toml` contract
and removes shorthand from the manifest schema.
Adds schema_version.

## Changed

- Renamed the repository identity section from `[repo]` to `[repository]`.
- Replaced abbreviated repository class value `spec` with `specification`.
- Updated schema field definitions and class requirements to use `repository`.
- Added the preferred package-matching CLI command:

  ```shell
  uvx se-manifest-schema validate-manifest --path SE_MANIFEST.toml --strict
  ```

- Kept `se-manifest` as a compatibility command alias.
- Made structured dependency records the only valid dependency declaration form.

## Added

- Added optional `[governance].authority_manifest` for repositories that
  declare an authority-surface manifest such as `.accountability/surfaces.toml`.

## Removed

- Removed acceptance of legacy string dependencies in `[depends].required`
  and `[depends].optional`.
- Removed migration language for legacy dependency strings
  from `manifest-schema.toml`.

## Migration

Update manifests from:

```toml
[repo]
class = "spec"
```

to:

```toml
[repository]
class = "specification"
```

Update dependencies from:

```toml
[depends]
required = [
  "structural-explainability/example@main",
]
optional = []
```

to:

```toml
[depends]
required = [
  { repository = "structural-explainability/example", kind = "semantic", version = "main", reason = "Declares the upstream semantic dependency." },
]
optional = []
```

If the repository declares an authority-surface manifest, add:

```toml
[governance]
authority_manifest = ".accountability/surfaces.toml"
```

and include the file in `[provides].artifacts`.

---

## [0.4.2] - 2026-05-30

### Added

- added class.paper

---

## [0.4.1] - 2026-05-23

### Added

- added to class.admin the .github repo

---

## [0.4.0] - 2026-05-23

### Added

- Added repository class support for generic contract engine repositories:
  - `engine`
- Added manifest class rules for contract engine repositories, including:
  - `se-{focus}-kit`
  - `se-{focus}-engine`
- Added contract role support for:
  - `authority`
  - `domain-contract`
- Added contract validation rules requiring contract repositories to declare:
  - `contract_role`
  - `contract_authority`
  - `contract_version`
- Added contract validation rules distinguishing root contract authorities from
  domain contracts:
  - contract authorities must not consume another contract
  - domain contracts must consume one upstream contract
  - domain contracts must not consume themselves
  - contract authority must equal the repository's own name

### Changed

- Updated contract repository name patterns to allow `*-record`
  repositories, including `accountable-record`, `judicial-record`, and
  `civic-record`, to declare `class = "contract"` when they define contracts
  rather than operational record systems.
- Updated manifest filename validation to allow both supported manifest names:
  - `SE_MANIFEST.toml`
  - `MANIFEST.toml`
- Replaced exact manifest filename validation with allowed manifest filename
  validation.
- Clarified that repository class is declared explicitly by `repository.class`; name
  patterns validate compatibility with the declared class and are not the sole
  source of class inference.

---

---

## [0.3.0] - 2026-05-06

### Added

- Packaged `manifest-schema.toml` into the source distribution and wheel for runtime access.
- Added command modules for `validate`, `validate-schema`, and `sync-version`.
- Added CLI command tests.

### Changed

- Refactored CLI handling into dedicated command modules.
- Replaced `.markdownlint.yml` with `.markdownlint-cli2.yaml`.
- Updated schema/package metadata for the 0.3.0 release.

### Removed

- Removed orchestration in favor of command-specific modules.

---

## [0.2.3] - 2026-05-01

### Added

Added two more `allowed_fields`:

```toml
[section.validation]
required = false
description = "Repository-local validation configuration."
allowed_fields = [
    "entrypoint",
    "strict_entrypoint",
    "tag_entrypoint",
]
```

---

## [0.2.2] - 2026-05-01

### Added

```toml
[field.validation.strict_entrypoint]
type = "string"
required = false

[field.validation.tag_entrypoint]
type = "string"
required = false
```

---

## [0.2.1] - 2026-04-30

### Added

In pyproject.toml, added:
force-include = {"manifest-schema.toml" = "se_manifest_schema/manifest-schema.toml"}

---

## [0.2.0] - 2026-04-30

### Added

- Standalone repository `se-manifest-schema` extracted from `se-constitution`
- Canonical manifest schema file: `manifest-schema.toml`
- `manifest_schema` field in `[exports]` for schema discovery
- New repository class: `manifest_schema`
- Local validation command for validating this repo `SE_MANIFEST.toml`
- Manifest loading utilities for schema and manifest validation
- `--strict` flag on `validate` command treats warnings as errors
- `--strict` enforced in pre-commit hook and CI

---

## Notes on Versioning and Releases

- We use **SemVer**:
  - **MAJOR** - breaking changes
  - **MINOR** - backward-compatible additions
  - **PATCH** - fixes, documentation, tooling
- Versions are driven by git tags.
- Tag `vX.Y.Z` to release.

## Release Procedure (Required)

Follow these steps exactly when creating a new release.

### Task 1. Update release metadata (manual edits)

1.1. IMPORTANT UPDATE ROOT FILE: `manifest-schema.toml` - update `version` when schema semantics or validator contract changes
1.2. `CITATION.cff` - update `version` and `date-released`
1.3. `CHANGELOG.md`: add section, move unreleased entries, update links
1.4. `pyproject.toml` - update build system `fallback-version`
1.5. `SE_MANIFEST.toml` - update `version`.

### Task 2. Set Up & Validate

Recommended on Windows. Keep tools updated and check Markdown (requires extra tooling).

```shell
git update-git-for-windows
uv self update
uvx pup-clean@latest
uvx pup-clean@latest --delete
npx markdownlint-cli2 --fix
```

Required. Update GitHub Actions and
pin all action references to specific vx.y.z SHAs.
Then audit the resulting GitHub configuration
for security findings.
Informational/ignored and some suppressed are fine.

```shell
uvx gha-tools@latest autoupdate --pin=all -s specific --write .github/workflows
uvx zizmor@latest .github/
```

Always last. Get situated for release.
If Mac/linux, use `bash sit.sh`.

```shell
./sit.ps1
uvx cffconvert --validate
uvx --with packaging validate-pyproject pyproject.toml
# uvx se-manifest-schema validate-manifest --strict

uv run se-manifest validate-role-capability-map
uv run se-manifest validate-schema --strict
uv run se-manifest validate-manifest --strict
uv run se-manifest check-version
# uv run se-manifest verify-graph is NOT required to pass

# generate and check CODEOWNERS
uvx se-codeowners generate --strict --output .github/CODEOWNERS
uvx se-codeowners check

./rel.ps1
./sit.ps1
```

### Task 4. Commit, push, tag

```shell
git add -A
git commit -m "Prepare X.Y.Z"
git push -u origin main
```

Verify actions run on GitHub. After success:

```shell
git tag vX.Y.Z -m "X.Y.Z"
git push origin vX.Y.Z
```

### Task 5. Verify tag consistency

```shell
uv run se-manifest check-version --require-tag
```

Confirms CITATION.cff version matches the pushed git tag.
Run this after `git push origin vX.Y.Z`; it will fail before that point.

## Only As Needed (delete a tag)

```shell
git tag -d vX.Y.Z
git push origin :refs/tags/vX.Y.Z
```

## Links

[Unreleased]: https://github.com/structural-explainability/se-manifest-schema/compare/v0.9.2...HEAD
[0.9.2]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.9.2
[0.9.1]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.9.1
[0.9.0]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.9.0
[0.8.1]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.8.1
[0.8.0]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.8.0
[0.7.0]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.7.0
[0.6.1]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.6.1
[0.6.0]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.6.0
[0.5.2]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.5.2
[0.5.1]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.5.1
[0.5.0]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.5.0
[0.4.2]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.4.2
[0.4.1]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.4.1
[0.4.0]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.4.0
[0.3.0]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.3.0
[0.2.3]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.2.3
[0.2.2]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.2.2
[0.2.1]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.2.1
[0.2.0]: https://github.com/structural-explainability/se-manifest-schema/releases/tag/v0.2.0

<!-- markdownlint-enable MD024 -->
