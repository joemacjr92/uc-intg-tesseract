# Post-merge release workflow review — 2026-12-16

**Status:** post-merge audit complete; no release action taken.  
**Repository:** [joemacjr92/uc-intg-tesseract](https://github.com/joemacjr92/uc-intg-tesseract)  
**Reviewed main commit:** `a6cd58a2b50ce743f018dd17a3751f143f444d9a`  
**PR:** [#15 — Redesign release workflow with staged Docker promotion](https://github.com/joemacjr92/uc-intg-tesseract/pull/15)  
**Merge commit:** `d2688351de5452e0e8cf88507d856dce813ed245`

This document supersedes earlier release-workflow status snapshots where they conflict with the facts below. It is a record of the review, not authorization to run a release.

## 1. Repository state verified

- PR #15 is merged.
- GitHub `main` currently points to `a6cd58a2b50ce743f018dd17a3751f143f444d9a`.
- The merged release workflow and validation workflow were reviewed on `main`.
- The latest main validation run, [#49876926044](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49876926044), completed successfully against that exact main SHA on 2026-12-16.
- The validation job passed setup, dependency installation, package metadata checks, actionlint, Python compile checks, unit tests, Ruff, and cleanup.
- No workflow was dispatched as part of this audit.

## 2. Published tags and releases

The following tags were present on GitHub:

| Tag | Target commit |
|---|---|
| `v0.1.0` | `54c2bed6197ea7c50d9c2135c074de1bfe1ac9fc` |
| `v0.1.1` | `a4acf873cd1da0fec21600f784f9e3c48b65272b` |
| `v0.2.0` | `1ffadab20601b8e50f0f507be9c17634d28f355e` |
| `v0.3.0` | `a4690ebcfcc7356dbc7c5072305d03b24204d2dc` |

All four corresponding GitHub releases were published. The v0.3.0 release has the ARM64 archive and SHA-256 checksum assets. No new tag or release was created or changed during this review.

**Historical provenance note:** the existing v0.3.0 tag/release has a previously documented provenance discrepancy against an older legacy build run. Preserve the published tag and release; do not retag, rebuild over, or rewrite them as part of future cleanup.

See the [published releases](https://github.com/joemacjr92/uc-intg-tesseract/releases).

## 3. Files reviewed on main

- `.github/workflows/release.yml`
- `.github/workflows/validate.yml`
- `README.md`
- `docs/RELEASE_WORKFLOW_REVIEW.md`

The release workflow supports manual versioned invocation and tag-triggered execution. It validates stable SemVer and version metadata, requires a selected source commit to be on main, runs the reusable validation workflow, builds the ARM64 package, stages a multi-platform Docker image under a commit-specific tag, verifies image metadata/platforms, then promotes the verified digest to version and latest tags. It has guards for existing tags/releases, recovery, and latest-tag rollback.

The validation workflow is read-only and runs package metadata checks, actionlint, compile checks, unit tests, and Ruff.

**Static assessment:** no demonstrated code blocker was found in the merged workflow during this review. The workflow has not yet been proven end-to-end by a new release execution. In particular, static review is not a substitute for validating the first real GHCR staging/promotion and GitHub release publication.

## 4. GHCR verification limitation

The repository-specific GHCR package inventory could not be independently read through the available GitHub access during this audit. Therefore, this review does **not** certify the current GHCR tags, digests, or staging-tag inventory.

Before any future publication attempt, inspect GHCR using authenticated, read-only registry access. Determine whether the intended version tag, commit-specific staging tag, or `latest` already exists and compare its digest and OCI revision/version annotations. Do not overwrite or clean up images as part of an inventory check.

## 5. Documentation drift identified

The prior release-workflow review document on `main` contains an older main SHA and an outstanding-validation note. Those statements are superseded by this review: main is `a6cd58a2b50ce743f018dd17a3751f143f444d9a`, and validation run #49876926044 passed on that exact SHA.

The `tests-and-docs` branch should retain this current audit and link to it from the development/release handoff. Historical snapshots should remain identifiable as historical rather than being silently treated as current state.

## 6. Safe next-release procedure

1. Start with a read-only inventory of remote branch heads, tags, GitHub releases, workflow runs, and GHCR tags/digests.
2. Confirm the exact release version and source commit. Verify the source commit is on `main` and the package metadata agrees.
3. Inspect the exact workflow revision on `main`; confirm the latest validation run passed for the selected SHA.
4. Check for existing tag, release, staging image, version image, and latest image state. Treat partial prior runs as recovery cases, not as permission to overwrite.
5. Confirm the ARM64 artifact and Docker manifest/platforms can be produced from the selected source. Do not create another candidate branch or run a redundant candidate build unless a specific validation gap requires it.
6. Present the exact version, source SHA, intended workflow entry point, expected tag/image changes, and any existing partial state.
7. Wait for the user's explicit approval before dispatching a release, creating/moving a tag, publishing a GitHub release, pushing/promoting Docker images, or changing `latest`.
8. After an approved run, verify the final tag target, release assets/checksum, and GHCR digests/platforms.

## 7. Change-control rules

- GitHub remote state is authoritative; inspect it before relying on a local checkout or old handoff snapshot.
- Do not modify `main`, merge branches, create/move/delete tags, create/publish releases, push/promote Docker images, or dispatch release workflows without explicit approval.
- Do not modify the existing v0.3.0 tag or release.
- Do not redesign the merged workflow without a demonstrated defect.
- Avoid redundant builds and repeated validation runs. Reuse a successful run only when it is for the exact source SHA and workflow/check set required.
- Keep the release workflow audit and current release state documented on `tests-and-docs`.
