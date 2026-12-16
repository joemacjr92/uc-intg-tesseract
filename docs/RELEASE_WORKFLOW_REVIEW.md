# Release Workflow Redesign — Review Findings

**Review date:** 2026-12-16  
**Status:** Merged into `main` via PR #15 on 2026-12-16  
**Merge method:** Squash merge  
**Merge commit:** `d2688351de5452e0f8cf88507d856dce813ed245`  
**Scope:** Shared CI validation and the unified production release workflow.

## Executive summary

The release workflow has been corrected to separate Docker build verification from publication of production tags. It builds and verifies a commit-specific staging image first; only after the ARM64 package and staging image both pass verification does the final publishing job create a manual Git tag and promote the staging digest to the versioned image tag and `latest`.

Workflow permissions now default to read-only. GHCR write permission is limited to the staging/promotion job, and GitHub content write permission is limited to the final publishing job. The publishing job is serialized because it advances the mutable `latest` tag.

The redesign was merged to `main` by PR [#15](https://github.com/joemacjr92/uc-intg-tesseract/pull/15). The release workflow has not been executed as a production release. No production tag, GitHub Release, versioned Docker image, or `latest` image was created or changed during this redesign. The existing v0.3.0 release and its artifacts remain untouched.

## Existing v0.3.0 provenance — do not modify

The live GitHub records confirm a source mismatch in the existing v0.3.0 release:

- `main` was at `38289ffed897f46abbb65ad70a6cadddb52ad284`.
- The successful legacy release workflow run [#49853545779](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49853545779) ran from that main commit and built both the ARM64 package and multi-platform Docker image.
- The published `v0.3.0` tag points to `a4690ebcfcc7356dbc7c5072305d03b24204d2dc`.
- The GitHub Release is already published and contains the ARM64 package and checksum.

Therefore, the legacy run's build source and the published tag target are different commits. This redesign intentionally does not alter `v0.3.0`, its tag, its release assets, or the already-published Docker tags.

## Release workflow design

### 1. Resolve and validate one source

The manual entry point accepts a stable version and a source ref. The selected commit must be reachable from `main`. The tag entry point validates the pushed tag format and the tagged commit's reachability from `main`. Both routes verify that `driver.json` and `pyproject.toml` match the release version.

The reusable validation workflow runs against the resolved commit SHA. It checks package metadata, actionlint, Python compilation, unit tests, and Ruff.

### 2. Build artifacts before creating a manual tag

After shared validation:

- The ARM64 Remote package and SHA-256 checksum are built and uploaded as a workflow artifact.
- The multi-platform Docker image is built from the same SHA and pushed only under the commit-specific staging tag `build-<source-sha>`.
- The staging manifest is checked for matching OCI version and revision annotations and exactly one `linux/amd64` and one `linux/arm64` platform.

The staging tag is separate from the production version tag and `latest`. An existing staging tag is reused only after verifying its metadata and platforms; mismatches fail closed. This supports recovery after an interrupted run without silently replacing a prior staging image.

For manual dispatch, the Git tag is created only after both package and Docker build verification have succeeded. For tag-push entry, the tag necessarily already exists.

### 3. Publish only after build verification

The final publishing job:

1. Creates the manual Git tag if this was a manual dispatch and no matching tag existed.
2. Checks that the current `latest` revision is an ancestor of the release source SHA before advancing it.
3. Promotes the verified staging digest to the versioned Docker tag and `latest`.
4. Verifies the promoted versioned tag and `latest` both resolve to the staging digest and retain the expected metadata/platforms.
5. Creates a draft GitHub Release, uploads only missing ARM64 package/checksum assets, verifies downloaded assets and checksum, and publishes the release.

If a versioned image tag already exists during recovery, its digest must equal the verified staging digest. A different digest is never overwritten.

### 4. Permissions

The workflow default is `contents: read`.

- Source resolution and ARM64 build: `contents: read`.
- Docker staging build: `contents: read`, `packages: write`.
- Final tag/release/image promotion: `contents: write`, `packages: write`.

The reusable validation workflow retains read-only contents permission. No job receives broad write permissions merely because another job needs them.

### 5. Concurrency and recovery

The final publishing job uses a shared concurrency group for updates to the mutable `latest` tag. GitHub Actions allows one running and at most one pending job per concurrency group; a newer pending run can replace an older pending run. A canceled waiting release must therefore be deliberately rerun. The source-ancestry guard is fail-closed but is not an atomic registry compare-and-swap.

For a partial release, rerun the same version against the exact same source SHA with `resume_existing=true`. The workflow verifies existing tags, staging images, versioned images, and draft releases before reuse. Existing release assets are retained; only missing assets are uploaded. Published releases and mismatched images/tags are not overwritten.

GitHub Releases and GHCR cannot be updated atomically. If a step fails after tag creation or image promotion, inspect the complete partial state before resuming. Do not delete or move tags or overwrite published assets as a shortcut.

## Validation evidence and limitations

- Shared validation passed on commit `4bf125c27f6703578a140b8e8adee934e35ef4d0` in Actions run [#49871772616](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49871772616).
- After the release-flow redesign, the full shared validation also passed on commit `62478d2d6a2851358f65e1c26c5617664c3faa1d` in Actions run [#49873815798](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49873815798). That run completed all steps, including actionlint, compilation, unit tests, and Ruff, on the then-current review commit. The final branch-head validation is tracked separately below.
- Final pre-merge branch-head validation passed in Actions run [#49874190761](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49874190761) on commit `4b31d63ddf44efa47305f9a708d1f2da6ee3e71e`; actionlint, Python compilation, unit tests, and Ruff all passed.
- After merge, Main Branch Validation run [#49876654414](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49876654414) started on the merge commit but was canceled when the follow-up documentation commit superseded it.
- Main Branch Validation run [#49876738867](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49876738867) completed successfully on `305bd36cbf08443310fa807f19ebfae518f1481f`; actionlint, compilation, unit tests, and Ruff all passed. The current `main` head is `67edec85f56ac3080d37a05a57990928af567a99`, which adds only a documentation clarification after that successful validation.
- The production release workflow has not been run end-to-end. GHCR staging/promotion and GitHub Release publication remain unverified in a real release, by design; this review did not authorize production publication.
- Final branch-head validation passed in Actions run [#49874013190](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49874013190) on commit `083bdd676d61546f71880038cea3a448496a98d5`; actionlint, Python compilation, unit tests, and Ruff all passed.
- Static workflow linting and shared validation do not prove that registry promotion or release recovery works against live GHCR/GitHub state. The first future release should be monitored carefully.

## Repository boundaries

- The redesign is merged; `main` is the source of truth at `d2688351de5452e0f8cf88507d856dce813ed245`.
- PR #15 is closed and merged.
- The working branch `chore/release-workflow-redesign` is now historical; do not continue development on it.
- Do not modify the existing v0.3.0 tag, GitHub Release, assets, or Docker tags.
- Do not create a production tag, publish a GitHub Release, or publish versioned/`latest` Docker tags without explicit approval.
- The commit-specific staging image is an intermediate GHCR artifact created by a release run; it is not a production release tag.

## Current state and next steps

- [x] Release workflow redesign merged into `main` via PR #15.
- [x] Final pre-merge validation passed.
- [ ] Confirm post-merge Main Branch Validation run #49876654414 completes successfully.
- [ ] Before the next release, perform a focused read-through of the merged workflow and confirm the intended release version/source SHA and current GitHub/GHCR state.
- [ ] For the first real release using this workflow, explicitly monitor staging build, ARM64 package build, tag creation, Docker digest promotion, and GitHub Release publication. Do not assume a successful validation workflow proves those live publishing steps work.
- [ ] Only run a production release after the user explicitly approves the version and release operation.

## Handoff

The next work session should begin by checking the post-merge Main Branch Validation run on `d2688351de5452e0f8cf88507d856dce813ed245`. If it passed, review the release workflow on `main` and plan the first release using it. Do not run the release workflow, create tags, or publish to GHCR until the user explicitly authorizes the specific release.
