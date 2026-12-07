# Frontend replacement: inventory (step 1 of the plan, #257)

Taken on `main` at a9a8cdd, 7 Dec 2026. This is step 1 of `DECISIONS/2026-11-25-replace-react-frontend-plan.md`. It lists what has to change; it changes nothing.

## How to reproduce the lists

```bash
# Direct references outside the React folder (51 files at a9a8cdd). Lock files and DECISIONS/ are left out on purpose.
git grep -n -i -E "csv-table-hub|lovable" -- . ':!csv-table-hub-main' ':!*package-lock.json' ':!DECISIONS'

# The folder itself (87 tracked files)
git ls-files csv-table-hub-main

# References that do not name the folder: the React image, its systemd unit, npm and vitest steps
git grep -n -E "te-frontend|frontend\.Dockerfile|start-frontend|test_react_ui|\.output/server|npm (ci|run)|vitest" -- . ':!csv-table-hub-main' ':!*package-lock.json' ':!DECISIONS' ':!docs' ':!*.md'
```

Step 6 is done when the first command prints nothing outside `DECISIONS/`.

## What is in the React folder

`csv-table-hub-main/` has 87 tracked files: 12 `components/ui/` files (shadcn), 20 vitest files in `src/__tests__/`, 6 fixture files in `scripts/`, the routes, libraries and config. Six files name Lovable: `AGENTS.md`, `package.json` (`@lovable.dev/vite-tanstack-config`), `vite.config.ts`, `src/lib/export.ts`, `src/lib/lovable-error-reporting.ts` and `src/routes/__root.tsx`.

## References outside the folder, by kind

| Kind | Where | What it does |
|---|---|---|
| CI | `.github/workflows/quality-gate.yml` (lines 536 to 733) | Three jobs use the folder: the accessibility job (`npm ci`, vitest, the Vite dev server), the browser job (`npm run build`, served for `e2e/`) and the frontend job (lint, type-check, build, lock check). They cache on `csv-table-hub-main/package-lock.json`. |
| CI | `.github/workflows/container-bundle.yml` (lines 18, 33) | Path filters `csv-table-hub-main/**` for push and pull request triggers. |
| Dependabot | `.github/dependabot.yml` (line 31) | npm updates for `/csv-table-hub-main`. This is the source of the open Dependabot PRs for the folder. |
| Container | `container/frontend.Dockerfile`, `container/frontend-entrypoint.sh`, `container/docker-compose.yml`, `container/build_bundle.sh`, `container/install.sh`, `container/install.ps1` | The `te-frontend` image: `COPY csv-table-hub-main/`, `npm ci`, `npm run build`, served by Node. |
| Docker context | `.dockerignore` (lines 59, 60) | Excludes `csv-table-hub-main/node_modules` and `dist`. |
| Offline bundle | `scripts/offline/build_bundle.sh`, `scripts/offline/install.sh` | Builds React prebuilt into the bundle and installs the `te-frontend` systemd unit (port 3000) beside `te-streamlit`. |
| Scripts | `scripts/start-frontend.ps1`, `scripts/check_bundle_egress.py`, `scripts/security_audit.py`, `scripts/select_tests.py`, `Makefile` (lines 79, 81) | Start the React dev server; scan the React build for outside connections; run `npm audit` on the folder; map frontend changes to the accessibility job; the `make` target for the egress scan. |
| Config | `env.dev.example`, `requirements-a11y.txt`, `api/config.py` (comment on the dev port) | Dev setup notes for the React app. |
| Browser tests | `e2e/conftest.py` (lines 124, 130), `e2e/preflight.py`, `e2e/test_react_ui.py` (89 lines), `e2e/README.md` | Build and start the React server for browser tests; check its `node_modules`; React-only UI tests. |
| Accessibility tests | `tests/accessibility/conftest.py`, `stub_api.py`, `test_accessibility.py`, `README.md` | Start the React dev server and scan it; the stub API satisfies React's zod schemas. |
| Unit tests that depend on the folder, its image or its CI jobs | `tests/unit/test_sovereignty.py`, `test_reproducible_builds.py`, `test_tooling_issues.py`, `test_security_audit.py`, `test_e2e_preflight.py`, `test_ci_parallel_jobs.py`, `test_ci_quality_gate.py`, `test_offline_streamlit_packaging.py`, `test_container_image_hardening.py`, `test_container_bundle_sbom.py` | Each asserts something about the React folder, its image or its CI jobs. Each has to change or go in step 6. |
| Code comments | `api/services/reports.py`, `streamlit_app/exports.py`, `tests/unit/test_streamlit_exports.py`, `test_streamlit_outcomes.py`, `test_streamlit_review.py` | Cite React files the Streamlit code was ported from. These are history, not dependencies. Reword to cite the plan instead. |
| Docs | 16 files in `docs/`, plus `README.md` (3), `claude/project-status.md` (3), `streamlit_app/README.md`, `tests/README.md` | Largest: `docs/BUG_REPORT.md` (46 mentions), `HANDOFF-20261104.md` (5), `QUICKSTART.md` (4), `STANDARDS_AUDIT.md` (4), `VCRM.md` (4). The full list is the first command above. Bug reports that describe React defects are records and stay. |

The `csv-table-hub-main.zip` archive that was once at the repo root is no longer tracked on `main`.

## Parity checklist: each React screen against its Streamlit counterpart

"Counterpart exists" means the file is on `main` and has tests of its own in `tests/unit/` and `e2e/`. I have not re-run those tests for this list, and I have not re-checked behaviour screen by screen; step 2 does that for any row marked open.

| React | Streamlit | Tests | State |
|---|---|---|---|
| Sign-in (`auth.tsx`, `session.ts`) | `app.py`, `auth.py`, `views/sign_in.py` | `test_streamlit_shell.py` (unit and e2e) | Counterpart exists |
| Session expiry, sign-out clears state (`user-storage.ts`, #176) | `auth.py` | `e2e/test_streamlit_shell.py` | Counterpart exists |
| Change password, session menu | `views/change_password.py`, `app.py` | `test_streamlit_shell.py` | Counterpart exists |
| Upload, preview, column mapping (`_authenticated/index.tsx`, `csv-preview.ts`, `file-bytes.ts`) | `views/upload.py`, `upload_model.py` | `test_streamlit_upload.py`, `test_streamlit_upload_model.py`, `e2e/test_streamlit_upload.py` | Counterpart exists |
| Job outcome rules (`job-outcome.ts`) | `outcomes.py` | `test_streamlit_outcomes.py` | Counterpart exists |
| Imported files list | `views/files.py`, `files_model.py` | `test_streamlit_files.py` | Counterpart exists |
| Review screen (`review-table.tsx`, `review.$uploadId.tsx`) | `views/review.py`, `review_model.py` | `test_streamlit_review.py`, `e2e/test_streamlit_review.py` | Counterpart exists |
| Import history (`audit.tsx`, `audit-log.ts`) | `views/history.py`, `history_model.py` | `test_streamlit_history.py`, `e2e/test_streamlit_history.py` | Counterpart exists |
| Server audit events (`ServerAuditEvents.tsx`) | second view in `views/history.py` | `test_streamlit_history.py` | Counterpart exists |
| Exports with the formula-injection guard (`export.ts`) | `exports.py` | `test_streamlit_exports.py` | Counterpart exists |
| API client (`csv.functions.ts`) | `api_client.py` | `test_streamlit_api_client.py` | Counterpart exists |
| Saved mapping templates (`mapping-templates.ts`) | none | none | Dropped by the owner, 24 Nov |
| "App changelog" (`audit-log.ts`) | none | none | Dropped by the owner, 24 Nov |
| History bulk selection, "Retry", "Print / save as PDF" | none | none | Dropped on the plan's defaults (not asked separately) |
| OIDC sign-in in the UI | none | none | Not built; React never had it. Owner, 24 Nov |
| Error page and error capture (`error-page.ts`, `error-capture.ts`, `lovable-error-reporting.ts`) | none found | none | **Open:** check what a person sees when Streamlit fails, and whether anything here is needed. The Lovable reporter goes with the folder. |
| Mobile layout (`use-mobile.tsx`) | none found | none | **Open:** check Streamlit on a phone-width screen, or record that it is not needed. |
| Offline API address (`__OFFLINE_API_BASE__` rewrite) | environment variable (plan, step 5) | `test_offline_streamlit_packaging.py` | Packaging, plan step 3 |

## What this changes in the plan

1. **The Azure host is already decided.** `DECISIONS/2026-11-16-streamlit-migration-plan.md` records Azure Container Apps in `cae-te-prod` (decided 24 Nov), with Terraform in `infra/terraform-prod`. The plan of 25 Nov listed it as open. That was wrong. The remaining work in step 3 is the clean-VM dry run (#60) and the WebSocket and 50 MiB checks on Azure.
2. **Most parity rows are already decided.** The owner confirmed on 24 Nov what to drop (templates, changelog, the audit-log page). Only two rows are open: the error page and the mobile layout.
3. **The rollback decision conflicts with an earlier one.** The 24 Nov record says React stays for one release as the rollback. The owner has since asked for a full replacement. Step 6 needs one answer: delete with no waiting release (tag the last React commit), or wait one release.
4. **Many tests have to change, not only be deleted.** Ten unit-test files depend on the React folder, its image or its CI jobs (see the table). Deleting the folder without changing them fails CI, so step 6 includes them.
5. **The open Dependabot PRs for the folder** (#416, #420, #423, #424, #425) come from `.github/dependabot.yml` line 31. Closing them without removing that entry lets Dependabot open new ones. The entry goes in step 6, or earlier if the owner wants the PRs to stop sooner.
