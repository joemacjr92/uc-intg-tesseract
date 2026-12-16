# Tesseract VP — release preparation audit

Prepared: 2026-12-16

Purpose: establish a safe, review-first process for the next release. This document is planning only. It is not approval to promote code, run a build, publish Docker images, create a tag, or publish a release.

## 1. Current release baseline

Latest published release: v0.2.0. Its tag points to main commit 1ffadab20601b8e50f0f507be9c17634d28f355e. The release contains the ARM64 archive uc-intg-tesseract_vp-0.2.0-aarch64.tar.gz and the tesseract_vp.hash SHA-256 file. Earlier releases are v0.1.0 and v0.1.1. Both driver.json and pyproject.toml report 0.2.0 on the current main baseline. The next version has not been selected.

Do not overwrite, move, delete, or recreate any existing release or tag.

## 2. Current branch state (GitHub remote)

| Branch | Head | Role / state |
|---|---|---|
| main | 1ffadab20601b8e50f0f507be9c17634d28f355e | Published v0.2.0 baseline; unchanged |
| feature-validation | 3cc9dc41b5dc72de3e5a36ed8e8c335d4298960c | 19 commits ahead of main; runtime feature work |
| tests-and-docs | Updated by current documentation commits | Tests, CI, docs, and byte-identical runtime mirrors |
| tests/expand-unit-coverage | 7e9641a037c2b3d0594c87c49d9e265cd68064e | Additional branch discovered during audit; inspect before any cleanup or promotion |

Runtime files previously verified byte-identical between feature-validation and tests-and-docs include device.py, driver.py, api_client.py, dtm_button.py, dtm_parser.py, and native_button.py. Re-verify every file under intg_tesseract before promotion.

The feature-validation branch is 19 commits ahead of main. The tests-and-docs branch contains the authoritative tests and documentation plus runtime mirrors. Do not assume that merging either branch directly is the correct release operation. Inspect the full commit-level and file-level diffs first.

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

Tests workflow run #232 passed compile, 104 unit tests, and Ruff at code/test commit a9e8ff1c1a3b6e4784a6056097e36c61f5f3b03f. The subsequent docs-only commits passed in Tests workflow run #237 at the then-current docs branch head. Earlier incremental runs failed and were corrected; do not describe every run as green.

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
There is no guard rejecting workflow_dispatch from a feature branch. Dispatch from the wrong ref could build unpromoted code, push Docker tags including latest, and create a release tag pointing at that branch commit.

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
7. Propose and approve a main-only release guard, complete test gate, version-consistency check, concurrency strategy, and safe Docker publication sequence.
8. Only after approval, build a candidate artifact from the exact approved commit without prematurely moving latest or publishing a public release.
9. Inspect bundle layout, executable, metadata, checksum, and Docker image architecture/tags.
10. Install the candidate bundle on a test Remote or the user's Remote only with explicit agreement; confirm startup, setup, entity creation, and basic controls.
11. Present exact commit SHA, version, test evidence, artifact names/hashes, Docker tags, and release notes. Wait for explicit approval before publishing or promoting mutable tags.
12. Publish only the specifically approved artifacts and tags. Verify the final release, tag target, assets, and container tags afterward.

## 7. Hard change-control rules

- No modification of main without explicit approval.
- No merge, rebase, force-push, tag creation/movement/deletion, release creation/publication, Docker push, or build dispatch without explicit approval.
- Never dispatch the current build workflow from a feature branch.
- Do not promote tests-and-docs wholesale without reviewing its diff and extra commits.
- Never use a stale local checkout as source of truth; inspect GitHub remote refs first.
- Keep runtime changes on feature-validation during development and mirror them byte-for-byte to tests-and-docs.
- Keep tests, CI, and authoritative docs on tests-and-docs.
- Preserve v0.2.0 and all earlier releases.

## 8. Starting point for the next chat

Read this document and docs/DEVELOPMENT_HANDOFF.md first. Begin with a read-only audit. The goal is to prepare a controlled release plan, not to perform the release. Present the branch promotion strategy and required workflow safeguards for approval before making changes.
