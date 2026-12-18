# Cubeage GitHub Actions Infrastructure

Org-wide GitHub Actions configuration and shared reusable workflows.

For generic Rust formatting, Clippy and tests, call
`SylphxAI/.github/.github/workflows/rust-ci.yml@main` directly.
Keep game-specific checks in the caller.

## macOS CI Runner

iOS builds run on macOS runners provided by Sylphx Runners, not on
GitHub-hosted macOS runners. The reusable workflow asks for the labels
`[self-hosted, sylphx, macos, standard]`. Xcode version and capacity are set by
Sylphx Runners.

## Keel pin check

Call this workflow from a private repository that can use the Sylphx runner
pools. It checks out the caller's commit and runs the shared Keel pin policy.
Pull requests and merge groups are compared with their base; a manual run
checks every pin. The result is the job's pass or fail; there are no outputs.

```yaml
jobs:
  keel-pin-check:
    permissions:
      contents: read
    uses: Cubeage/.github/.github/workflows/keel-pin-check.yml@main
    secrets:
      CUBEAGE_CI_READER_APP_ID: ${{ secrets.CUBEAGE_CI_READER_APP_ID }}
      CUBEAGE_CI_READER_APP_KEY: ${{ secrets.CUBEAGE_CI_READER_APP_KEY }}
```

Keep the caller's existing event triggers and pass both read-only GitHub App
secrets explicitly. If the check already gates merges through `ci-ok`,
keep the calling job in that gate's `needs`. Keep a thin local caller if the
standalone trigger or manual workflow must remain available.

## Stack conformance

Use the shared workflow on pull requests and merge groups. It delegates to
[SylphxAI stack conformance](https://github.com/SylphxAI/.github/blob/main/docs/stack-conformance.md),
including the forward-only `no-new-rsa` rule. It compares with the event base
and fails if the base is unavailable. It does not scan unchanged RSA as new debt.

```yaml
jobs:
  stack-conformance:
    uses: Cubeage/.github/.github/workflows/stack-conformance.yml@main
```

Add this job to the caller's existing required verdict. If the caller already
runs the upstream action on both events and gates its result, keep that one
check. Landing the shared workflow does not enroll other repositories, nor
does this forward-only check attest to their existing cryptography.

## Other shared files

- `.github/workflows/firebase-app-distribution.yml`: reusable workflow that
  uploads an Android APK to Firebase App Distribution. The caller stores its
  APK directory with the shared `run-store@main` action in the same workflow run,
  grants `id-token: write`, and passes that entry as `artifact-name`. The
  workflow header includes a paired producer/caller example. Entries last seven
  days; a missing or unreadable entry fails before Firebase authentication.
  The uploader verifies the official Firebase CLI checksum before passing
  a temporary credential file to it. This is a transient handoff, with no
  historical-build durability promise.
- For new repositories, use the shared
  [CI recipe](https://github.com/SylphxAI/.github/blob/main/docs/ci-template.md)
  with real build and test commands. Current CI policy lives in AnyAgents
  `org:standards/reasonable-security-perimeter-vs-allowlist-traps`.
- `.github/workflows/ci.yml`: the required `ci-ok` verdict includes workflow and
  runner validation, action tests, and shared secret scanning. Track `@main`
  for remote actions and reusable workflows in enterprise `.github` repos
  (including `SylphxAI/.github` and `Cubeage/.github`); other remote Actions and
  reusable workflows require full 40-character commit SHAs.
- `.github/actions/game-standard/`: the shared check that keeps a title's
  `game-standard.toml` in step with the Cubeage Game Standard: the module MUST
  rules it answers, its declared first-download and cold-start budgets, and its
  live-ops calendar. It carries rule ids, levels and module names only, and
  title repositories call it from a copy of
  `workflow-templates/game-standard.yml` (a private repository runs it on
  `sylphx-linux-standard`). Every pull request runs mode `pr`; a release
  workflow passes `mode: release` and the built artifact, which must then fit
  the declared budget. Its tests run in
  `.github/workflows/game-standard-action.yml`.
- `.github/actions/ftl-daily-budget/`: the guard a title's Test Lab step runs
  immediately before `gcloud firebase test`. It counts the day's Test Lab steps
  in the project (midnight to midnight, America/Los_Angeles) from the Tool
  Results API and fails the job when the run would pass the daily allowance -
  physical 3, virtual 10 - with the message that spending needs owner approval.
  It fails closed whenever it cannot prove the count. Its tests run in
  `.github/workflows/ftl-daily-budget-action.yml`.
- `scripts/pages-publish.sh`: the one Cloudflare Pages upload every Keel
  title's `scripts/deploy_pages.sh` calls, fetched at a pinned commit from
  `https://raw.githubusercontent.com/Cubeage/.github/<sha>/scripts/pages-publish.sh`.
  It takes only `CLOUDFLARE_API_TOKEN` (Pages Edit): the repository secret in
  CI, `op://Sylphx/wdzsmplds7qlnrjvjhfdkjqqxu/credential` on the desk. The
  Global API Key is owner-only and the script clears it before uploading.
  Usage: `pages-publish.sh <dir> <project> [branch] [-- <wrangler flags>]`;
  workflows fetch it the same way and call it in place of `wrangler pages deploy`.
- Repositories with several workflows also carry a `ci-ok` workflow: the one
  required check of the merge queue, which waits for every other check.
- `sylphx-linux-control` is the reserved control pool: its Kueue queue never
  lends and never borrows, so a seconds-long gate never waits for quota behind
  build jobs. This public repository uses a free GitHub-hosted runner instead.

---

## iOS Builds — Quick Start

### Step 1: Add GitHub Secrets to your repo

Go to your repo → **Settings → Secrets and variables → Actions** and add:

| Secret | Value |
|--------|-------|
| `BUILD_CERTIFICATE_BASE64` | Your Apple Distribution `.p12` cert, base64 encoded |
| `P12_PASSWORD` | Password you set when exporting the `.p12` |
| `PROVISIONING_PROFILE_BASE64` | Your App Store `.mobileprovision`, base64 encoded |
| `KEYCHAIN_PASSWORD` | Any random strong string (e.g. `openssl rand -base64 32`) |

**How to encode your files:**
```bash
# On your Mac:
base64 -i Distribution.p12 | pbcopy          # → paste as BUILD_CERTIFICATE_BASE64
base64 -i AppStore.mobileprovision | pbcopy   # → paste as PROVISIONING_PROFILE_BASE64
```

**How to export your .p12:**
1. Open Keychain Access
2. Find your "Apple Distribution: ..." certificate
3. Right-click → Export → save as `.p12` with a password
4. Encode it: `base64 -i YourCert.p12 | pbcopy`

### Step 2: Create workflow file

Copy `.github/workflows/` → create `.github/workflows/ios-build.yml` in your repo:

```yaml
name: iOS Build

on:
  push:
    branches: [main]
  workflow_dispatch:

jobs:
  build:
    uses: Cubeage/.github/.github/workflows/ios-sign-and-build.yml@main
    with:
      scheme: YOUR_SCHEME_NAME    # replace with your Xcode scheme
      export-method: app-store    # app-store | ad-hoc | development
    secrets:
      BUILD_CERTIFICATE_BASE64: ${{ secrets.BUILD_CERTIFICATE_BASE64 }}
      P12_PASSWORD: ${{ secrets.P12_PASSWORD }}
      PROVISIONING_PROFILE_BASE64: ${{ secrets.PROVISIONING_PROFILE_BASE64 }}
      KEYCHAIN_PASSWORD: ${{ secrets.KEYCHAIN_PASSWORD }}
```

That's it. The reusable workflow handles everything else.

---

## Security Model

Each build gets a **completely isolated temporary keychain** that is:
- Created fresh for every build run (name includes `run_id + run_attempt`)
- Deleted immediately after build completes (even on failure)
- Never shared between concurrent builds or different orgs

This is the same pattern used by GitHub's hosted runners and Fastlane match.

**What runs on the runner:**
- Xcode + system tools (persistent)
- Your source code (via `actions/checkout`, deleted after job)
- Your signing cert (temp keychain only, deleted after job)
- Your provisioning profile (UUID-named file, deleted after job)

**What never persists on the runner:**
- Your Apple ID credentials
- Your signing certificates
- Your provisioning profiles

---

## Simulator Builds (no signing required)

For unit tests or simulator builds, no secrets needed:

```yaml
- name: Test
  run: |
    xcodebuild test \
      -scheme MyApp \
      -destination 'platform=iOS Simulator,name=iPhone 16' \
      -configuration Debug
```

---

## Reusable Workflow Parameters

| Input | Default | Description |
|-------|---------|-------------|
| `scheme` | (required) | Xcode scheme name |
| `configuration` | `Release` | `Debug` or `Release` |
| `export-method` | `app-store` | `app-store`, `ad-hoc`, `development`, `enterprise` |
| `xcode-path` | `/Applications/Xcode.app` | Path to Xcode.app |

---

## Multiple Signing Identities

Each repo manages its own secrets independently. Different repos in different orgs can have different Apple Developer accounts — there's no shared state on the runner.

---

## Runner Maintenance

Runners are managed by Sylphx Runners. A runner defect or an Xcode update
request goes to a `SylphxAI/cloud` issue labelled `platform-request`.
