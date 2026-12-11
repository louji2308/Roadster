DP-06-WAIVER (6 Dec 2026): H personally authorises agents to read docs/sample for real-document validation. Signed: Loujan
Once it's committed, I'll start the real-document validation.
One thing to check before you paste it. The Notice says the sample "shall not be shared, published or used for any other purpose." It links the sample on Google Drive, and the documents in docs/sample look like that material. So the waiver covers hackathon use only. My plan: the sample-derived results go only into the portal submission and never into the public repository. Tell me if you want that changed.


DP-06-WAIVER-3 (H, 6 Dec 2026): H personally authorises agents to read the organiser sample under Demo/ for hackathon validation only. Results stay in submission/private-outputs and never enter the public repository. Signed: Loujan

DP-UI-OVERRIDE (H, 7 Dec 2026): The UI design source is docs/HTML Template.html and docs/Figma Design Template.pdf only. For UI work, AGENTS.md section 11 and DESIGN.md are superseded. Orchestrator O may assign UI work directly without a lane claim. Signed: Loujan
H-01 ANSWERED (8 Dec 2026, H): the deadline is Mon 14 Dec 2026, 11:00 IST. No other date applies. Time is not the constraint; quality is. (Recorded by executor per PLAN H-01.)
H-03 ANSWERED (8 Dec 2026, H): the project repository is public. Only the sample under Demo/NH* is confidential and must never be committed, published, or sent anywhere. Confidentiality scans run before every push (P7-05/P7-06 become continuous).
P0-16 ANSWERED (8 Dec 2026, H): no history rewrite. One historical commit with a sample-derived page-count estimate stays as is; disclosed here only.
Sample location (H): the sample sits in ~/roadster-private/sample/Demo (outside the repo), which is where roadster/sample_cli.py expects it (ROADSTER_PRIVATE/sample). Tell the executor if it should be placed back under Demo/NH* inside the repo working tree; both are gitignored.

H-04 DONE (8 Dec 2026, H approved): Vercel production alias taken offline with the Vercel CLI (alias rm of roadster-louji2308-7257s-projects.vercel.app, roadster-rho.vercel.app, roadster-git-main-louji2308-7257s-projects.vercel.app). Production deployment roadster-8ag7cbgd2 kept (reversible). vercel.json now sets git.deploymentEnabled.main=false so a push cannot re-publish. Re-enable only when the real product is ready (vercel alias set). Unrelated projects (hirex, kappan, lyra) untouched.

P0-11 waiver status (executor record, 11 Dec 2026). H-02 default applied: blind access; DP-06-WAIVER and DP-06-WAIVER-3 are on file. Note: the executor's earlier sample runs (6 to 8 Dec 2026, outputs kept under ~/roadster-private/) used these waivers, so the phrase 'unused by the executor' is not accurate. H to confirm the wording (see the 11 Dec handover); no waiver text has been edited.

H decision (11 Dec 2026, H chose option B): the corrected executor note above stands as the record of the waiver status. The template wording 'unused by the executor' is not used. This is logged as a change to P0-11's criterion (AGENTS 3, change log).
