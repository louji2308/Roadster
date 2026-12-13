# Hackathon demonstration plan

## Readiness

**The review workflow works. The demonstration still needs a verified cross-document case and clearer evidence presentation.** The current build passed a browser run from upload through a saved officer review and both downloads. That run used a generated QA package and exercised one chainage-length conflict. It verifies the workflow. The submission needs independently checked cases from a permitted real DPR package.

The [hackathon notice](Hackathon%20Notice.pdf) calls for technical-schedule validation, cross-document consistency checks, and sample outputs with traceable evidence. The demo should show a discrepancy, how the reviewer checks its source, and how the decision reaches an export.

| Current observation | Why it matters | Demo readiness |
| --- | --- | --- |
| The findings register follows two large template sections and a second run overview. At 1280 × 720 the first screen shows filters and totals, with the findings below it. | Judges have to scroll to reach the work the officer came to do. | Put the review queue first. |
| The generated length case was detected, but the detail displayed the stated length beside the start chainage. The rule actually compares it with the length derived from both endpoints. | A reviewer can leave with the wrong explanation of the discrepancy. | Fix and verify the displayed comparison before using a derived finding. |
| The register offers severity, verdict, rule, status, and search filters. The current list path preserves source order. The overview labels aggregate rule checks as page checks and counts inconclusive findings in its survived total. | Priority order and count labels need to be trustworthy at a glance. | Make order and counts explicit and verify them against the stored run. |
| Evidence crops, workbook cells, coverage, abstentions, officer review, and exports are available. The PDF currently includes every observation. | Review is demonstrable. A high-volume run can produce a letter too long for the demonstration. | Prepare a short selected-observation letter and retain the full workbook. |
| The local API at port 8000 reported contract 2.2.0 at inspection. The current checkout declares 2.3.0, which exposes the detailed overview route. | A browser connected to the older process cannot show the complete overview. | Rehearse against the intended build and verify the API before recording. |

## Proposed officer dashboard

```text
Project · completed run ID · document scope      Open Coverage    Exports
Pages read / total   Checks made / eligible   Open reviews   Unassessed checks

Review queue       Verdict   Severity   Category   Document   Status   Search
Observation                        Location     Sources        Severity       State
[Issue in plain language]          [Km / cell]   [A and B]      [Tier]          [Open]
                                                Open evidence →

More detail        Documents     Coverage and abstentions     Rules     Accuracy
```

- **Queue.** Show an actionable row on the first screen at 1280 × 720. Sort open observations by severity, with a stable secondary order. Use plain-language category labels with rule IDs available on demand. Each row should identify the location, the source documents, the verdict, and the review state. Move register pagination beside the register.
- **Counts.** Use one summary for the stored run. Keep page counts per document, checked and eligible counts per rule input, and officer review states distinct. Keep unread material and abstentions visible and linked to Coverage. A zero severity tier should remain a genuine zero. An unavailable count should read “not reported.”
- **Evidence.** Keep both marked source locations together with raw values, comparable units, basis, and revision where recorded. Derived checks should show the calculation and its operands. Show the applicable source or governing ambiguity, the reason the rule raised the observation, and the next review action. Retain the machine-generated marking.
- **Drill-down.** Use the matrix to explain a cross-document structure case. Keep the main queue broad enough for chainage, quantities, workbook, and other findings. Move document inventory, rule details, and assurance figures below the queue or behind focused links.

## Prepare the cases in this order

| Priority | Work | Acceptance check |
| --- | --- | --- |
| P0 | Fix the evidence display for the chosen cases. Check the register, detail, PDF, and XLSX from the same fresh run. | Reported values have the same meaning in all four places. A derived length names the two endpoints and displays their computed difference. |
| P0 | Put the queue first and fix ordering and misleading metrics. | The first screen shows a reviewable row. Sort order stays stable after filtering and paging. Summary, register, and full workbook totals reconcile. |
| P0 | Preflight a permitted real package on the current build. Select verified observations only after opening the original sources. | Have one schedule-to-report or drawing conflict, one independent non-structure finding, and one Coverage example. Record the run ID, observation IDs, source locations, and expected dispositions locally. |
| P0 | Prepare the outputs. | The short PDF covers the chosen observations, sources, suggested action, and coverage summary. The full XLSX includes the corresponding IDs and the complete run record. If a selected PDF export is still pending, use the workbook as the full register and label any separately prepared demonstration excerpt. |
| P1 | Add one legitimate difference and one authority ambiguity where the chosen package supports them. | A conversion, revision, or basis difference is handled appropriately, and governing ambiguity is visible without a guessed authority. Keep disabled or unsupported checks out of the claimed demo results. |

## Six-minute walkthrough

| Time | Show | Judge takeaway |
| --- | --- | --- |
| 0:00–0:35 | Identify the project, its document types, and the completed run. Briefly show Intake or the recorded processing stages. | The results came from one uploaded DPR package. |
| 0:35–2:15 | Open a schedule-to-report or drawing conflict. Show both source locations, the matched item, comparable values, and which source governs or remains unresolved. | The judge can trace the inconsistency to its source. |
| 2:15–3:15 | Switch categories to a chainage, quantity, or cost issue. Show the relevant interval or arithmetic and its evidence. | Review spans multiple types of DPR problems. |
| 3:15–4:10 | Open Coverage. Show one unread page, unresolved reference, or skipped assessment with its reason. Include a legitimate difference if available. | The judge can see the boundary of what was assessed. |
| 4:10–5:05 | Record one justified officer decision with a short note. Reopen the finding to show the status persisted. | The prototype supports an accountable review workflow. |
| 5:05–6:00 | Open the short draft letter and full workbook. Follow one observation ID from the queue to an export. Close with coverage, the limitations, and any measured review figures. | The observations are usable in a review and remain traceable. |

## Recording and submission checks

- Rehearse on the updated API. If processing exceeds the presentation slot, show the processing stage briefly, then open an explicitly identified pre-completed run of the same package.
- Keep the generated QA run and tests as engineering evidence. For the submission, use evidence cleared for the intended audience. The owner handles any restricted sample on their machine.
- Show actual severities. A verified Minor conflict is a useful case. Give review precision only with its reviewed denominator. Treat recall as unmeasured without an independently labelled set.
- Check the concept note, demonstration, evidence outputs, validation documentation, and source archive against the [notice map](NOTICE-MAP.md). Update stale claims about extraction and rule-card status from the build being demonstrated.
- Keep a local backup of the authorized evidence outputs and the same run ID for a live demo. Use the existing [setup instructions](../README.md) for the local API and UI.
