# Deploy the synthetic demo to Vercel

Status: **draft.** The Vercel config, API entry and deployed-mode guard are not on this branch yet. This page covers the steps that apply now.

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
3. **Framework Preset:** Other. Use FastAPI only once the API entry is on the branch and Vercel detects it.
4. **Build Command:** `pnpm --dir ui install --frozen-lockfile && pnpm --dir ui build`
5. **Output Directory:** `ui/dist`
6. **Environment variables** (Production and Preview; planned, see status above):

   | Name | Value | Why |
   |---|---|---|
   | `ROADSTER_DEPLOY` | `1` | Turns on deployed mode and its guard |
   | `ROADSTER_MODE` | `SYNTHETIC` | Mode comes from config, not inference |
   | `VITE_API_BASE` | *(empty)* | UI calls `/api` on the same origin |

7. Deploy. Do not add a Vercel Storage or database integration; the demo does not use one.

No Vercel token or GitHub app setting is needed beyond the normal Git import. Credentials stay with the owner.

## What the deployed demo does and does not do

- **Does:** serves only the synthetic package (seed 0). Every response carries mode `SYNTHETIC`, and the UI shows the SYNTHETIC watermark.
- **Does not:** read `.private/`, `Demo/`, `docs/sample/` or `data/public/`. It never runs the real-document pipeline. The import and run endpoints are job stubs that execute nothing.
- **Reviews reset.** Officer reviews saved in the demo are written to `/tmp` inside one function instance. They can disappear at any time, including between requests. Do not rely on them.
- **Read-only code.** The function cannot write to the repository. All writes go to `/tmp`.
- **Machine-generated output.** Every finding is labelled MACHINE-GENERATED — FOR OFFICER REVIEW. This is a prototype; it confers no right or preference in any NHAI procurement.

## After the first deploy

- Open `/api/meta` on the deployment and confirm `"mode": "SYNTHETIC"`.
- Open `/workbench` directly (not from the home page) to confirm the SPA fallback works.
- Check the build log for the Python version and the install command Vercel actually ran.
