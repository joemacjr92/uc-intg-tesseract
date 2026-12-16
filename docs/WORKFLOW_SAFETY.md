# Release workflow safety

This document records the current release-process boundaries. The latest detailed audit is [Post-Merge Release Workflow Review](POST_MERGE_RELEASE_WORKFLOW_REVIEW.md).

## Current workflow architecture

The merged release workflow on `main` is `.github/workflows/release.yml`. The reusable validation workflow is `.github/workflows/validate.yml`.

The release workflow supports a manual, versioned invocation and a version-tag trigger. It validates the selected source/version, requires the source commit to be on `main`, runs the reusable validation workflow, builds the ARM64 Remote package, stages a multi-platform Docker image under a commit-specific tag, verifies the staged image, then promotes the verified digest to version and `latest` tags. It includes guards for existing tags/releases, resumable partial state, and rollback protection for `latest`.

The validation workflow is read-only and checks package metadata, actionlint, Python compilation, unit tests, and Ruff.

## Verified post-merge state — 2026-12-16

- PR #15, “Redesign release workflow with staged Docker promotion,” is merged.
- Main: `a6cd58a2b50ce743f018dd17a3751f143f444d9a`.
- Merge commit: `d2688351de5452e0e8cf88507d856dce813ed245`.
- Main validation run [#49876926044](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49876926044) passed on the exact main SHA.
- Published tags/releases: v0.1.0, v0.1.1, v0.2.0, and v0.3.0.
- v0.3.0 tag target: `a4690ebcfcc7356dbc7c5072305d03b24204d2dc`; its published release includes the ARM64 archive and SHA-256 checksum.
- No release workflow was dispatched and no tag, release, or image was modified during the audit.

The repository-specific GHCR tag/digest inventory was not independently accessible during the audit. Do not claim it has been verified. Before a future release, inspect GHCR with authenticated read-only registry access and record existing staging, version, and `latest` digests/annotations.

## Before any future release

1. Read [Post-Merge Release Workflow Review](POST_MERGE_RELEASE_WORKFLOW_REVIEW.md).
2. Recheck remote refs, tags, releases, workflow runs, and GHCR state. GitHub is authoritative.
3. Select and record the exact version and source SHA; verify the source is on `main` and metadata matches.
4. Confirm validation passed for that exact SHA. Do not rerun successful checks unnecessarily.
5. Inspect existing GHCR tags/digests and any partial release state before resuming or publishing.
6. Present the exact planned operation and expected external changes.
7. Wait for explicit user approval before dispatching a release, creating/moving tags, publishing a release, pushing/promoting Docker images, or moving `latest`.
8. Verify the published tag target, release assets/checksum, and image digests/platforms after the approved run.

## Hard change-control rules

- No main modification, merge, tag operation, release publication, Docker push/promotion, or release dispatch without explicit approval.
- Do not modify or replace the existing v0.3.0 tag/release. Its historical provenance discrepancy is documented; preserve it.
- Do not redesign the merged release workflow without a demonstrated defect.
- Do not create redundant candidate branches or run redundant builds. Use exact-SHA validation evidence when it satisfies the release gate.
- A successful static review or CI run is not proof of end-to-end GHCR/release publication.
