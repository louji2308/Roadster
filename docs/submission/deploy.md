# Deploy the synthetic demo to Vercel

Status (2026-12-08): deployed. The Vercel project `louji2308-7257s-projects/roadster` has a Production deployment in Ready state, and preview deployments are created on each push. The deployment URL requires Vercel SSO (Deployment Protection). The production domain `roadster.p0s.dev` did not resolve from the environment used for this check. See [`CURRENT-STATE.md`](../CURRENT-STATE.md) for the measured facts. The pre-connect checks below were written for the first connection; they were not re-run in the 2026-12-08 check.

## Repository visibility

The GitHub repository `louji2308/Roadster` is **public** (confirmed by the owner). Vercel can connect to it without private-repo access.

Because the repo is public, its **full git history is public too**, including deleted files and old commits. Run the scan below over all history before any deploy branch is pushed.

## Before you connect (required)

Run these from the repo root on the deploy branch. Report counts only; never print matched lines.

1. **Full-history path check** (counts of forbidden paths ever committed):

   ```powershell
   git log --all --name-only --pretty=format: | Select-String -Pattern '^(Demo/|docs/sample/|\.private/|data/public/|submission/private-outputs/)' | Measure-Object | Select-Object -ExpandProperty Count
   ```

   Expected: `0`.

2. **Tracked-file check** (current index only):

   ```powershell
   git ls-files | Select-String -Pattern '^(Demo/|docs/sample/|\.private/|data/public/|submission/private-outputs/)' | Measure-Object | Select-Object -ExpandProperty Count
   ```

   Expected: `0`.

3. **Ignore check** (path-only, exit code per path):

   ```powershell
   git check-ignore -q Demo/NH-x .private/x docs/sample/x data/public/x
   ```

   Check each path separately if needed; each must be reported as ignored.

4. **Content scan over full history.** Run `uv run python tools/check_confidentiality.py` on the working tree. Then scan `git log --all -p` against the owner's private term list. Report only the number of hits. Do not print the terms or any matching line.

If any count is above zero, **stop. Do not push and do not connect Vercel.** Rewriting public history needs a separate review.

## Connect the repo in Vercel (owner, dashboard)

1. Vercel dashboard → **Add New → Project → Import Git Repository** → select `louji2308/Roadster`.
2. **Root Directory:** repository root (leave default).
3. **Framework Preset:** leave on auto-detect (FastAPI, from `requirements.txt`).
4. **Build and output settings:** leave the dashboard fields empty. `vercel.json` sets the build command (`pnpm --dir ui install --frozen-lockfile && VITE_API_BASE= pnpm --dir ui build`) and the output directory (`ui/dist`).
5. **Environment variables:** none are required. `api/index.py` sets `ROADSTER_DEPLOY=1` and `ROADSTER_MODE=SYNTHETIC` itself. Optional: `ROADSTER_DATA_DIR`, which must be outside the repo and must not point under `.private/`, `Demo/`, `docs/sample/` or `data/public/`. Startup is refused otherwise.
6. Deploy. Do not add a Vercel Storage or database integration; the demo does not use one.

No Vercel token or GitHub app setting is needed beyond the normal Git import. Credentials stay with the owner.

## What the deployed demo does and does not do

- **Does:** serves only the synthetic package (seed 0). Every response carries mode `SYNTHETIC`, and the UI shows the SYNTHETIC watermark.
- **Does not:** read `.private/`, `Demo/`, `docs/sample/` or `data/public/`. It never runs the pipeline. Package upload, import and run return 403 `DEPLOY_READ_ONLY` when `ROADSTER_DEPLOY=1`.
- **Reviews reset.** Officer reviews saved in the demo are written to `/tmp` inside one function instance. They can disappear at any time, including between requests. Do not rely on them.
- **Read-only code.** The function cannot write to the repository. All writes go to `/tmp`.
- **Machine-generated output.** Every finding is labelled MACHINE-GENERATED — FOR OFFICER REVIEW. This is a prototype; it confers no right or preference in any NHAI procurement.

## After the first deploy

- Open `/api/meta` on the deployment and confirm `"mode": "SYNTHETIC"`.
- Open `/workbench` directly (not from the home page) to confirm the SPA fallback works.
- Check the build log for the Python version and the install command Vercel actually ran. Confirm that only `requirements.txt` was installed, not the full `pyproject.toml` set.
- Routing on Vercel's edge was not tested locally. If `/api/meta` returns HTML or `/workbench` returns 404, report it; the fix is in `vercel.json`.
