# Release Workflow Redesign — Review Findings

**Review date:** 2026-12-16  
**Working branch:** `chore/release-workflow-redesign`  
**Base branch:** `main`  
**Scope:** CI consolidation and the new unified production release workflow.

## Executive summary

The redesign replaces the old v0.3.0-specific release workflow with one reusable validation workflow and one version-driven release workflow. The branch is based directly on the current `main` commit and is not behind it. No pull request has been merged, no production tag has been created or moved, and no GitHub Release or Docker image has been published by this redesign.

The workflow implementation is substantially in place, but it is **not yet approved as production-ready**. The release workflow has not been executed end-to-end because doing so would create production artifacts. The latest actionlint attempt exposed a shellcheck warning in the linter invocation; that invocation has been corrected and must pass in CI before this review is closed.

## Existing v0.3.0 provenance — do not modify

The live GitHub records confirm a source mismatch in the existing v0.3.0 release:

- `main` is at `38289ffed897f46abbb65ad70a6cadddb52ad284`.
- The successful legacy release workflow run [#49853545779](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49853545779) ran from that main commit and built both the ARM64 package and multi-platform Docker image.
- The published `v0.3.0` tag points to `a4690ebcfcc7356dbc7c5072305d03b24204d2dc`.
- The GitHub Release is already published and contains the ARM64 package and checksum.

Therefore, the legacy run's build source and the published tag target are different commits. This redesign intentionally does not alter `v0.3.0`, its tag, its release assets, or the already-published Docker tags.

## Implemented design

### Shared validation

`.github/workflows/validate.yml` is the single validation implementation, callable by other workflows and manually dispatchable. It checks:

1. `driver.json` and `pyproject.toml` versions match and use stable `MAJOR.MINOR.PATCH` format.
2. Python sources compile.
3. Unit tests pass.
4. Ruff passes.
5. GitHub Actions workflow definitions pass actionlint.

The main-branch workflow and PR/feature-branch workflow both call this reusable workflow instead of maintaining separate copies of the validation steps.

### Unified release workflow

`.github/workflows/release.yml` has two entry points:

- Manual dispatch with a version (without the `v` prefix), and an optional source ref reachable from `main`.
- A pushed `vMAJOR.MINOR.PATCH` tag.

Both routes resolve one exact source SHA and use it for validation and both builds. The manual route creates its tag only after validation and the ARM64 and Docker builds have succeeded.

The workflow includes:

- Version and source-reachability checks.
- Refusal to overwrite an existing tag, published release, or mismatched existing image.
- ARM64 Unfolded Circle package build and SHA-256 checksum.
- Multi-platform Docker build for `linux/amd64` and `linux/arm64`.
- Versioned GHCR image and `latest`, with OCI source/version/revision metadata.
- Verification of the exact two-platform set, image metadata, digest consistency, package checksum, uploaded release assets, and draft state before publishing.
- A guarded resume path for partial releases. Resume is allowed only when existing objects match the selected source SHA; existing release assets are never overwritten.

The Docker platform checks were tightened during this review to require exactly one `amd64` and one `arm64` manifest, rather than merely counting two matching entries. The Docker publishing job also has a shared concurrency group to prevent different version workflows from concurrently moving `latest`.

## Review and CI results

- Earlier branch validation run [#49864739605](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49864739605) passed Python metadata validation, compilation, unit tests, and Ruff. It predated the actionlint addition and is not evidence that the current workflow files passed actionlint.
- The first actionlint-enabled run [#49867641571](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49867641571) failed because shellcheck reported SC2046 on the command-substitution-based actionlint path.
- The invocation was changed to add the Go binary directory to `GITHUB_PATH` and call `actionlint` directly. The corrected workflow passed in [run #49871375389](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49871375389) on commit `965e1b444a958392faff2d38f448b6b451443c78`.
- The current release workflow has not been run as a release. Its actual GitHub Release publishing and GHCR publishing paths remain unverified in a live release.

## Remaining review items / operational cautions

1. **Final-head CI:** The full validation workflow is green on the review-doc commit. If any further code or workflow edits are made, require a new green run on that newer head.
2. **Release execution remains untested:** Do not describe this workflow as end-to-end release-tested until a future, explicitly approved version is run.
3. **Serialized latest publishing:** The Docker publishing job now uses a shared concurrency group, so only one release can update `latest` at a time. GitHub Actions keeps at most one pending run in a concurrency group; if several releases are queued, a newer pending run can replace an older pending run. A canceled release must be explicitly rerun. The ancestry check remains a fail-closed guard, not an atomic registry compare-and-swap.
4. **Recovery is intentionally conservative:** If a release stops after creating a tag, image, or draft, rerun the same version against the same source SHA with `resume_existing=true`. If any existing object points elsewhere or has different contents, stop and investigate rather than overwriting it.
5. **Manual source selection:** The selected branch/commit must already be reachable from `main`, and both package metadata versions must equal the requested release version.

## Current repository state and boundaries

- Working branch: `chore/release-workflow-redesign`.
- Base: current `main` at `38289ffed897f46abbb65ad70a6cadddb52ad284`.
- The branch was confirmed ahead of main and not behind it at the time of review.
- The branch is not merged. No PR has been opened as part of this review.
- No production tag, release, asset, or Docker image has been created or changed by this work.
- Do not modify the existing v0.3.0 release or its provenance.

## Next step

The shared validation workflow is green, including actionlint. Review any subsequent edits and confirm their CI before preparing the branch for the user's approval to open a PR. Do not merge to `main`, create a production tag, run a release, or publish artifacts without explicit approval.
