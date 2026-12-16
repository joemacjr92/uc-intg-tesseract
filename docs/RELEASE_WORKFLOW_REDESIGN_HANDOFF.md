# Tesseract VP Release Workflow Redesign — Handoff

**Date:** 2026-12-16  
**Repository:** https://github.com/joemacjr92/uc-intg-tesseract  
**Status:** Audit complete; implementation not started.

## Executive summary

The v0.3.0 release exists. The latest release workflow run completed validation, ARM64 packaging, and multi-platform Docker publishing successfully. However, the audit found a provenance mismatch: the existing GitHub Release assets and the Docker image were built from different commits.

The redesign must establish one authoritative release pipeline that supports both manual version input and automatic version-tag triggers, validates before publishing, builds every deliverable from one exact source SHA, and publishes a GitHub Release only after all deliverables are verified.

## 1. Verified v0.3.0 status

Latest workflow run: https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49853545779

The run reported:
- Validation passed.
- Unit tests passed.
- Ruff passed.
- ARM64 package build passed.
- Docker AMD64 and ARM64 builds passed.
- GHCR version and `latest` tags were pushed.

Both Docker tags reported this digest:

`sha256:901e255caa19b2170cbc97a593efd8eb89b76d12534b09d73327ffb11a5b9f9d`

### Provenance mismatch

- Existing GitHub Release assets were built from commit `a4690ebcfcc7356dbc7c5072305d03b24204d2dc`.
- The latest Docker image and ARM64 workflow artifact were built from commit `38289ffed897f46abbb65ad70a6cadddb52ad284`.
- The latest ARM64 artifact was uploaded as a workflow artifact, not attached to the existing GitHub Release.

Therefore, matching version labels do not establish that the published package and Docker image came from the same source revision.

**Do not modify the existing v0.3.0 release or its assets as part of this redesign without separate explicit approval.**

## 2. Current workflow audit

The repository currently has three workflows:
- `.github/workflows/build.yml`
- `.github/workflows/tests.yml`
- `.github/workflows/release-build.yml`

Problems identified:

1. Compilation and unit tests are duplicated between normal CI workflows.
2. Ruff validation is inconsistent across normal CI.
3. The release workflow is hardcoded to version `0.3.0`.
4. The release workflow only supports manual dispatch.
5. There is no automatic tag-triggered release path.
6. It uploads an ARM64 workflow artifact but does not create and publish a GitHub Release.
7. It does not enforce that the release source commit is reachable from `main`.
8. It does not protect against existing tags/releases being overwritten.
9. It does not unify provenance verification for the ARM64 package and Docker image.
10. README release documentation needs to match the actual release process.

## 3. Proposed architecture

### Ordinary CI

Keep ordinary development CI fast and separate from publishing. Use a shared validation implementation so pull requests and branch CI do not duplicate the same checks.

Proposed structure:
- `ci.yml`: ordinary pull-request and branch validation.
- `validate.yml`: reusable validation implementation.
- `release.yml`: the single authoritative production release workflow.

Names may be adjusted after inspecting the current repository, but the separation of responsibilities should remain.

### Release entry points

The same release pipeline must support:

1. Manual dispatch with a version input, such as `0.3.1`.
2. Automatic dispatch when a version tag such as `v0.3.1` is pushed.

Both entry points must converge on the same validation, build, publish, and verification logic.

### Release pipeline

1. Resolve the exact source commit and version.
2. Confirm the source commit is reachable from `main`.
3. Verify the version in `pyproject.toml` and `driver.json`.
4. Validate compilation, unit tests, Ruff, and required release checks.
5. Build the ARM64 package and SHA256 checksum.
6. Build and publish the multi-platform Docker image for `linux/amd64` and `linux/arm64`.
7. Create a GitHub Release in draft state and attach the package and checksum.
8. Verify the published assets, checksums, Docker tags, digest, platforms, version, and source revision.
9. Publish the GitHub Release only after verification succeeds.

For a manual release, do not require the user to create a tag first. Create the version tag only after validation and builds have succeeded. For a tag-triggered release, use the tag's version and verify that its commit is reachable from `main`.

### Required safeguards

- All deliverables must come from the same exact source SHA and version.
- Existing tags and releases must never be silently overwritten.
- A failed or partially completed release must not be represented as successfully published.
- Keep the GitHub Release in draft state until all verification succeeds.
- Add concurrency protection keyed by release version.
- Provide a safe recovery path for partial publishing failures without rebuilding or overwriting immutable content.
- Preserve useful workflow artifacts/logs for recovery and diagnosis.

GitHub Releases and GHCR cannot be updated as one atomic transaction. If Docker publishing succeeds but GitHub Release publishing fails, the workflow must report failure and leave the release unpublished, with a safe recovery route.

## 4. Implementation boundaries

Implementation is to be done on a new branch after approval.

Until separately approved:
- Do not create or move tags.
- Do not modify the published v0.3.0 release or its assets.
- Do not merge into `main`.
- Do not force-push.
- Do not trigger unnecessary builds.
- Do not publish another release.
- Do not treat a successful build as proof that the release is complete.

The implementation should be reviewed and validated before any merge or production release.

## 5. Next-chat starting instructions

Start by inspecting the live repository state and current workflow files. Do not assume this handoff is still current without checking GitHub.

Then:
1. Confirm the current `main` branch, relevant branches, workflow files, and latest workflow state.
2. Reconfirm the v0.3.0 provenance mismatch without changing the release.
3. Create a new implementation branch only after the user approves proceeding.
4. Implement the redesigned CI/release workflow architecture on that branch.
5. Update documentation and add tests or workflow validation where appropriate.
6. Review the diff and explain exactly what changed.
7. Run appropriate validation; avoid unnecessary production release builds.
8. Stop before merging, tagging, or publishing. Obtain separate explicit approval for those actions.

## 6. Key references

- Repository: https://github.com/joemacjr92/uc-intg-tesseract
- Latest workflow run: https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49853545779
- Docker-publishing fix merge commit: `38289ffed897f46abbb65ad70a6cadddb52ad284`
- Earlier ARM64 build commit: `a4690ebcfcc7356dbc7c5072305d03b24204d2dc`
- Latest ARM64 workflow artifact ID: `17025237262`
- Latest Docker digest: `sha256:901e255caa19b2170cbc97a593efd8eb89b76d12534b09d73327ffb11a5b9f9d`
