# Release workflow safety

This document describes the safe release workflow boundaries for Tesseract VP.

## 1. Main branch validation

`.github/workflows/build.yml` is validation-only. It runs on pushes to `main` and performs:

- Python compilation.
- Unit tests.
- Ruff linting.

It has read-only repository permissions. It has no manual dispatch trigger and does not build release artifacts, publish Docker images, create tags, or create GitHub releases.

## 2. ARM64 candidate artifact

`.github/workflows/candidate.yml` is the only candidate-build workflow.

- It is manually dispatched from `tests-and-docs`.
- The operator supplies an explicit `source_ref`; use a full commit SHA for release candidates.
- It resolves and records the checked-out source SHA.
- It verifies `driver.json` and `pyproject.toml` versions match.
- It runs compilation, unit tests, and Ruff.
- It builds the ARM64 install bundle and SHA-256 checksum.
- It uploads both as private, seven-day GitHub Actions artifacts.
- It uses read-only repository permissions.

A candidate build must not publish Docker images, create or move tags, or create GitHub releases. A successful candidate run is not authorization to publish.

## 3. Publication boundaries

Docker publication and GitHub release creation are separate operations, not part of candidate construction or main-branch validation.

For each publication operation:

1. Use the exact reviewed source commit and candidate artifact.
2. Require explicit operator approval immediately before the operation.
3. Keep Docker publication separate from GitHub release/tag creation.
4. Do not update the mutable `latest` Docker tag unless that is explicitly approved.
5. Verify the resulting image tags, release tag target, release assets, and checksums.

Dedicated manually dispatched publication workflows are intentionally not introduced as part of candidate preparation. They should be added only when the candidate artifact has been inspected and the exact publication scope is approved.

## 4. Current v0.3.0 preparation status — 2026-12-16

- Main release-ready runtime commit: `6adaf980a01de49593ae71747123eaddfd863a8c`.
- Target version: `0.3.0`.
- Latest published release remains `v0.2.0`.
- Candidate workflow exists on `tests-and-docs`; it has not yet been dispatched against the main commit.
- PR #9 proposes replacing the unsafe main workflow with validation-only CI: https://github.com/joemacjr92/uc-intg-tesseract/pull/9
- No v0.3.0 artifact, tag, GitHub release, or Docker image has been created or published.

Next release step after the workflow safety change is approved and merged: dispatch `candidate.yml` from `tests-and-docs` with `source_ref=6adaf980a01de49593ae71747123eaddfd863a8c`, then inspect the downloaded archive and checksum before considering any publication.
