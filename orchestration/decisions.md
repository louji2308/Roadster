DP-06-WAIVER (6 Dec 2026): H personally authorises agents to read docs/sample for real-document validation. Signed: Loujan
Once it's committed, I'll start the real-document validation.
One thing to check before you paste it. The Notice says the sample "shall not be shared, published or used for any other purpose." It links the sample on Google Drive, and the documents in docs/sample look like that material. So the waiver covers hackathon use only. My plan: the sample-derived results go only into the portal submission and never into the public repository. Tell me if you want that changed.


DP-06-WAIVER-3 (H, 6 Dec 2026): H personally authorises agents to read the organiser sample under Demo/ for hackathon validation only. Results stay in submission/private-outputs and never enter the public repository. Signed: Loujan

DP-UI-OVERRIDE (H, 7 Dec 2026): The UI design source is docs/HTML Template.html and docs/Figma Design Template.pdf only. For UI work, AGENTS.md section 11 and DESIGN.md are superseded. Orchestrator O may assign UI work directly without a lane claim. Signed: Loujan
H-03 ANSWERED (8 Dec 2026, H): the project repository is public. Only the sample under Demo/NH* is confidential and must never be committed, published, or sent anywhere. Confidentiality scans run before every push (P7-05/P7-06 become continuous).
P0-16 ANSWERED (8 Dec 2026, H): no history rewrite. One historical commit with a sample-derived page-count estimate stays as is; disclosed here only.
Sample location (H): the sample sits in ~/roadster-private/sample/Demo (outside the repo), which is where roadster/sample_cli.py expects it (ROADSTER_PRIVATE/sample). Tell the executor if it should be placed back under Demo/NH* inside the repo working tree; both are gitignored.
