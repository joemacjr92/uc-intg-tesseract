# Tesseract VP — release preparation audit

Prepared: 2026-12-16

Purpose: establish a safe, review-first process for the next release. This document is planning only. It is not approval to promote code, run a build, publish Docker images, create a tag, or publish a release.

## 1. Current release baseline

Latest published release: v0.2.0. Its tag points to main commit 1ffadab20601b8e50f0f507be9c17634d28f355e. The release contains the ARM64 archive uc-intg-tesseract_vp-0.2.0-aarch64.tar.gz and the tesseract_vp.hash SHA-256 file. Earlier releases are v0.1.0 and v0.1.1. Both driver.json and pyproject.toml report 0.2.0 on the current main baseline. The target next release is **v0.3.0**. This is the planned target only; the version metadata must be updated on the release source branch and verified before building. Do not create or move a v0.3.0 tag during preparation.

Do not overwrite, move, delete, or recreate any existing release or tag.

## 2. Current branch state (GitHub remote)

| Branch | Head | Role / state |
|---|---|---|
| main | 1ffadab20601b8e50f0f507be9c17634d28f355e | Published v0.2.0 baseline; unchanged |
| feature-validation | `6f7df670258abe0cedaa63008ef59bb6b2969b81` | 22 commits ahead of main at audit; runtime feature work |
| tests-and-docs | Current head to be rechecked after these documentation/workflow updates | Tests, CI, docs, and byte-identical runtime mirrors |
| tests/expand-unit-coverage | Discovered during audit; inspect before cleanup or promotion |

Runtime files previously verified byte-identical between feature-validation and tests-and-docs include device.py, driver.py, api_client.py, dtm_button.py, dtm_parser.py, and native_button.py. Re-verify every file under intg_tesseract before promotion.

The feature-validation branch is 22 commits ahead of main at the audit snapshot. The tests-and-docs branch contains the authoritative tests and documentation plus runtime mirrors. Do not assume that merging either branch directly is the correct release operation. Inspect the full commit-level and file-level diffs first.

## 3. Features intended for the next release candidate

### Existing v0.2.0 functionality
- Playback and HDMI signal sensors.
- Eighteen picture/tone-mapping Number controls.
- Aspect Ratio Select for the forced aspect_force override.

### DTM preset recall
Three momentary Buttons recall the Tesseract's DTM-only preset slots. Slot IDs and labels are discovered from GET /api/dtm-presets. Button names are the exact names returned by the API; IDs remain stable and slot-based. Recall uses GET /api/preset?dtm=<slot>. Names are rediscovered on connection/reconnection; a changed name is reflected after integration reload. The user confirmed button names and recall behavior. HDR10 parameter convergence and image-processing behavior were not separately measured and are outside the accepted integration scope. No save/delete controls, active-slot Select/sensor, or periodic name polling.

### Native OSD and navigation Buttons
Seven momentary Buttons: OSD, Up, Down, Left, Right, Select, Back.

OSD behavior:
- Fresh GET /api/status?lite=1 on each press.
- User-approved working assumption: top-level numeric osd=0 means off and osd=1 means on.
- Off sends POST /api/osd?show=1; on sends POST /api/osd?show=0.
- A device-level lock serializes read/decide/write; invalid status fails safely without a write.
- No OSD sensor, Switch, separate Show/Hide buttons, or background poll.

Navigation behavior:
- POST /api/key?code=<keycode>.
- Up 19, Down 20, Left 21, Right 22, Select 23, Back 4.
- The endpoint forwards Android key events to the foreground app; it does not guarantee OSD-specific navigation.

User-local validation on 2026-12-16:
- OSD toggle works correctly.
- Navigation buttons work, but the observed target is the Cube/foreground Android UI rather than the Tesseract OSD.
- The user considers this acceptable for now. It is not a release blocker and does not authorize further navigation-routing work.

## 4. Test and validation evidence

Tests workflow run **#246** passed on `feature-validation` commit `6f7df670258abe0cedaa63008ef59bb6b2969b81`: Python compilation, unit tests, and Ruff all succeeded. The run was manually dispatched and completed successfully. This is the current verified code/test SHA; any later candidate SHA must receive its own successful run.

User-local OSD/navigation testing is separate from CI and simulator validation. Simulator compatibility was reviewed at code level; do not claim a live simulator session unless one is separately performed.

Before promotion, run the complete current validation workflow against the exact proposed release SHA. Require compile, all unit tests, and Ruff. A green run on an earlier SHA is not sufficient.

## 5. Existing release workflow audit

Workflow: .github/workflows/build.yml

Current behavior:
1. Triggers on pushes to main and also supports workflow_dispatch.
2. Runs a test job (compile and unit tests).
3. Reads release version from driver.json.
4. Skips if the corresponding tag or GitHub release already exists.
5. Builds an ARM64 Remote install bundle using the Unfolded Circle PyInstaller builder image.
6. Builds and pushes multi-platform Docker images tagged v<version> and latest.
7. Creates a draft GitHub release with the ARM64 archive and SHA-256 checksum.

### Problems to fix or explicitly accept before another release

A. Manual dispatch is not restricted to main.
There is no guard rejecting workflow_dispatch from a feature branch. Dispatch from the wrong ref could build unpromoted code, push Docker tags including latest, and create a release tag pointing at that branch commit. The existing workflow remains unsafe and must not be dispatched.

B. Release test gate is weaker than normal CI.
The build workflow installs requirements.txt, runs compile and unit tests, but does not run Ruff. The separate Tests workflow runs Ruff. The release gate should run the same complete validation suite or require a verified check on the exact release SHA.

C. Version consistency is not asserted.
The workflow reads driver.json but does not verify pyproject.toml has the same version. Add a preflight check before building.

D. Docker publication precedes draft review.
The Docker job pushes both versioned and latest tags before the GitHub draft release is reviewed/published. Draft status does not protect Docker tags. Decide whether to build without publishing, publish only a versioned candidate tag, and defer latest until explicit final approval.

E. Main pushes trigger the release pipeline automatically.
Any promotion merge/push to main is a build/release event. Do not treat merging as harmless branch integration.

F. Concurrent workflow invocations.
Review duplicate/manual-plus-push execution and add concurrency protection or another deterministic guard so two runs cannot race to create the same version or overwrite mutable Docker tags.

G. Artifact verification must be explicit.
Inspect ARM64 archive structure, executable path, driver metadata, logo inclusion, archive filename, and SHA-256 checksum. Confirm the checksum matches the exact downloaded asset. A green workflow alone is not proof that the artifact is correct.

## 6. Proposed release-preparation sequence

This sequence is proposed for review; it is not permission to execute release actions.

1. Inventory remote heads, tags, releases, PRs, workflow runs, and local checkout status. Treat GitHub as authoritative.
2. Compare main, feature-validation, tests-and-docs, and the additional tests branch. Identify exactly which commits/files are intended for release.
3. Prove every runtime file intended for release matches between feature-validation and tests-and-docs.
4. Review the DTM and OSD/navigation diffs; exclude unrelated or experimental code.
5. Run complete tests/compile/Ruff against the exact candidate SHA. Inspect failures, not just the final status badge.
6. Verify driver.json, pyproject.toml, README, changelog/release notes, dependency pins, minimum Core API, and next version agree.
7. The isolated candidate workflow is maintained on tests-and-docs. It is manually dispatched from that branch, checks out an explicitly selected source ref (default `feature-validation`), validates version consistency and runs compile/unit/Ruff, then builds an ARM64 bundle and checksum as private workflow artifacts only. It must never publish Docker images, create tags, or create GitHub releases.
8. Once the release source is selected, update `driver.json` and `pyproject.toml` to `0.3.0` on the source branch, mirror the metadata to tests-and-docs, and confirm both match. README examples continue to describe the currently published v0.2.0 until v0.3.0 is actually published.
9. Build a candidate artifact from the exact selected source commit without prematurely moving latest or publishing a public release.
10. Inspect bundle layout, executable, metadata, and checksum. Docker image publication is deferred to the separately approved publication stage.
11. Install the candidate bundle on a test Remote or the user's Remote only with explicit agreement; confirm startup, setup, entity creation, and basic controls.
12. Present exact commit SHA, version, test evidence, artifact names/hashes, Docker tags, and release notes. Wait for explicit approval before publishing or promoting mutable tags.
13. Publish only the specifically approved artifacts and tags. Verify the final release, tag target, assets, and container tags afterward.

## 7. Candidate workflow

A separate workflow, `candidate.yml`, is intended solely for release-candidate construction. It is manually dispatched from `tests-and-docs`, checks out the requested source ref (default `feature-validation`), resolves and records the exact commit SHA, checks that `driver.json` and `pyproject.toml` agree, runs compile, all unit tests, and Ruff, then builds the ARM64 Remote bundle. It uploads the archive and SHA-256 checksum as short-retention GitHub Actions artifacts. It has read-only repository permissions and performs no Docker login/push, tag creation, GitHub release creation, or publication. The existing `build.yml` is unchanged and remains prohibited for manual dispatch.

The candidate workflow is not a publication workflow. A successful candidate run is not permission to publish or promote anything.

## 8. Hard change-control rules

- No modification of main without explicit approval.
- No merge, rebase, force-push, tag creation/movement/deletion, release creation/publication, Docker push, or build dispatch without explicit approval.
- Never dispatch the current build workflow from a feature branch.
- Do not promote tests-and-docs wholesale without reviewing its diff and extra commits.
- Never use a stale local checkout as source of truth; inspect GitHub remote refs first.
- Keep runtime changes on feature-validation during development and mirror them byte-for-byte to tests-and-docs.
- Keep tests, CI, and authoritative docs on tests-and-docs.
- Preserve v0.2.0 and all earlier releases.

## 9. Starting point for the next chat

Read this document and docs/DEVELOPMENT_HANDOFF.md first. Begin with a read-only audit. The goal is to prepare a controlled release plan, not to perform the release. Present the branch promotion strategy and required workflow safeguards for approval before making changes.


## 10. Updated release-preparation status — 2026-12-16

This section supersedes earlier snapshot values in Sections 1, 2, 4, and 6 where they differ.

### Version metadata

The planned release version is now set to **0.3.0** on both release-preparation branches:

- `feature-validation`: `driver.json` = 0.3.0; `pyproject.toml` = 0.3.0.
- `tests-and-docs`: `driver.json` = 0.3.0; `pyproject.toml` = 0.3.0.
- The `driver.json` blob is identical on both branches.
- The `pyproject.toml` files are identical on both branches.
- `pyproject.toml` on feature-validation now includes the `dev` extra (pytest, pytest-asyncio, Ruff) and matching pytest/Ruff configuration required by the candidate workflow.
- README installation examples remain on the currently published v0.2.0 until v0.3.0 is actually published.

### Current relevant commit SHAs

| Branch | Current relevant head | Notes |
|---|---|---|
| feature-validation | `5881b6a0e5f8b0110524ec6e9e133299d1e93bab` | Version 0.3.0 and development tooling metadata committed |
| tests-and-docs | `c92e328f5967a7942dce3bd1a43deba8522678fb` | Current head; mirrored version metadata plus release-preparation documentation and candidate workflow |
| main | `1ffadab20601b8e50f0f507be9c17634d28f355e` (last verified baseline) | Must remain untouched until explicit promotion approval |

### Latest CI evidence

- Tests workflow passed on feature-validation commit `5881b6a0e5f8b0110524ec6e9e133299d1e93bab`.
- Tests workflow passed on tests-and-docs commit `20aa089fc752ffb2e62ad49309664c2c63b21d70`.
- Both runs include the repository's compile, unit-test, and Ruff checks.

### Candidate build status

The isolated `.github/workflows/candidate.yml` is committed on tests-and-docs. It has not yet been manually dispatched. The next candidate run must be started from the tests-and-docs branch with `source_ref` set to the exact feature-validation SHA:

`5881b6a0e5f8b0110524ec6e9e133299d1e93bab`

Expected output: a private GitHub Actions artifact containing the ARM64 install archive and its SHA-256 checksum. The candidate workflow does not publish Docker images, create tags, or create a GitHub release.

Manual dispatch link: https://github.com/joemacjr92/uc-intg-tesseract/actions/workflows/candidate.yml

### Remaining work before publication

1. Run the candidate workflow from tests-and-docs against the exact feature-validation SHA above.
2. Inspect the candidate job logs and downloaded archive: verify archive filename/layout, executable placement, driver metadata/logo, and SHA-256.
3. Resolve any candidate-build failures; do not use the existing `build.yml`.
4. Review the complete branch/commit diff against main, including the DTM and OSD/navigation work and the additional `tests/expand-unit-coverage` branch. Confirm exactly what is intended for v0.3.0.
5. Prepare release notes and verify README/version references remain appropriate.
6. Decide and explicitly approve the promotion strategy to main. Do not assume that merging tests-and-docs wholesale is correct.
7. Only after candidate review and explicit approval: promote the approved source, create the v0.3.0 tag, and publish the approved GitHub/Docker artifacts. These are separate controlled actions.

### Change-control reminder

No changes have been made to main. No tag has been created or moved. No GitHub release has been created or published. No Docker image has been pushed. The legacy `build.yml` remains unsafe and must not be dispatched.


## 11. Post-merge release workflow audit — 2026-12-16 (supersedes older snapshots)

The current post-merge audit is recorded in [POST_MERGE_RELEASE_WORKFLOW_REVIEW.md](POST_MERGE_RELEASE_WORKFLOW_REVIEW.md). This section supersedes earlier workflow, main-SHA, validation, and published-version snapshots in this document where they conflict.

- PR #15 (“Redesign release workflow with staged Docker promotion”) is merged.
- Current main SHA: `a6cd58a2b50ce743f018dd17a3751f143f444d9a`.
- Merge commit: `d2688351de5452e0e8cf88507d856dce813ed245`.
- Main validation run [#49876926044](https://github.com/joemacjr92/uc-intg-tesseract/actions/runs/49876926044) passed on that exact SHA, including metadata checks, actionlint, compile, unit tests, and Ruff.
- Published tags/releases are v0.1.0, v0.1.1, v0.2.0, and v0.3.0. The v0.3.0 tag target remains `a4690ebcfcc7356dbc7c5072305d03b24204d2dc`; preserve the published tag and release.
- The merged `release.yml` and `validate.yml` were reviewed. The staged-image/digest promotion design and recovery guards look coherent in static review; no demonstrated code blocker was found.
- No new release workflow was dispatched and no tag, release, or Docker image was modified during the audit.
- GHCR tag/digest inventory could not be independently verified. Obtain authenticated read-only registry evidence before any future release action.

### Next release gate

Do not create another candidate branch or run another build by default. First identify the exact release version and source SHA, verify validation for that exact SHA, inspect current GitHub and GHCR state (including partial staging/promotion state), and present the planned operation. Wait for explicit approval before dispatching, tagging, publishing, pushing/promoting images, or moving `latest`. See the audit document for the full checklist and change-control rules.
