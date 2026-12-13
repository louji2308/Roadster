# Hackathon demonstration plan

## What the judges should be able to explore

The demonstration should open a completed run of a permitted real DPR package and give the judges access to **every observation in that run**. Each observation should lead directly to its evidence, the reason Roadster raised it, and the officer action. The presenter should open every populated category and let the judges choose observations to inspect.

The [hackathon notice](Hackathon%20Notice.pdf) calls for technical-schedule validation, cross-document consistency checks, and sample outputs with traceable evidence. The current browser rehearsal verified upload, review persistence, and both downloads. Its generated QA package exercised one chainage-length conflict, which establishes the workflow but gives no evidence of the breadth of a real submission run.

## Proposed Workbench

```text
Project · completed run ID · pages read · findings · reviews · coverage
Search           Verdict     Severity     Document     Chainage     Review status

FINDINGS TREE                                  SELECTED FINDING

Run                                            Plain-language issue and location
├─ Findings                                    Severity · Verdict · Review status
│  ├─ Document consistency
│  │  ├─ Width and dimension differences       Source A             Source B
│  │  │  └─ Each actual observation            Page or cell         Page or cell
│  │  └─ Conflicting source or revision        Marked source        Marked source
│  ├─ Road chainage and schedules              Stated value         Comparable value
│  ├─ Structures and counts
│  ├─ Quantities, cost and spreadsheets        How the rule reached this result
│  └─ Other results in this run                Governing source or ambiguity
└─ Coverage                                    Suggested action · Review controls
   ├─ Unresolved assessments                   Related observations · Export link
   └─ Unread or unassessed material
```

- **Tree and counts.** Group by issue area, then by rule, then by finding. Use plain-language labels with rule IDs available on demand. Show a unique finding total and open count on each branch. Every finding has one primary location in the tree. A related item can link to that location. Include a fallback branch for any rule that has no display label yet.
- **Breadth and priority.** Show all findings by default. Filters include severity, verdict, review status, source document, and chainage or asset when recorded. Within a branch, put open items first and order them by severity with a stable secondary order. Empty branches can be explained from Coverage when applicable. Counts for filtered results and the full run are labelled separately.
- **Selection and navigation.** Keep the tree visible while an observation is open. Give each finding a stable link in its run and expand the matching branch when the link is opened. Preserve the selected finding, filters, and expanded branches when returning from a source page. Support keyboard expansion, selection, and focus. Load evidence crops for the selected leaf so browsing a large run stays responsive.
- **Coverage branch.** Give unread pages, unresolved references, and skipped or ambiguous assessments their own drill-down with the reason and source location where available. Keep those counts separate from the findings total. An inconclusive finding remains in its rule branch and retains its verdict.
- **Work area.** Put the tree and an open finding on the first screen at 1280 × 720. Use one compact summary. Keep the document inventory, aggregate charts, rules, and assurance figures available through focused links.

### What every finding needs

| Evidence section | What the reviewer should be able to verify |
| --- | --- |
| Issue and location | What disagrees or needs attention, where it occurs, and which documents are involved. |
| Source readings | Clickable source locations with the raw wording or numbers, units, basis, and revision where recorded. |
| Reasoning | The actual values or operands the rule used. For a derived length, show both endpoints and the computed span beside the stated length. For a quantity or cost finding, show the inputs and recomputed amount. |
| Governance and uncertainty | The applicable source or governing ambiguity, relevant refutation results, and why the verdict and confidence level apply. |
| Decision and traceability | Suggested action, officer review controls and saved history, related observations, and the finding ID used in exports. |

The current generated length case displays the stated length beside the start chainage, while the rule compares it with the length calculated from both endpoints. Correct the detail and export together. Apply the same evidence audit across the populated branches before recording.

## Build and rehearsal gates

| Priority | Work | Acceptance check |
| --- | --- | --- |
| P0 | Build the findings tree from the current run's API results. Reuse the existing finding detail and review actions in the selection pane. | On a fresh run, the tree exposes every finding ID exactly once. Each leaf opens its evidence in one click. Search can recover any included finding, and a direct link opens the correct leaf. |
| P0 | Verify evidence across every populated category. | For every finding in the demonstration run, the owner checks that the evidence opens, supports the stated issue, and shows the right calculation or authority context. Review outcomes remain visible. Unread evidence and unsettled authority carry their actual status. |
| P0 | Reconcile the metrics and outputs. | Findings, branch totals, review states, and the full XLSX reconcile by finding ID. Rule-input checks are labelled as checks. Unread pages and abstentions reconcile with Coverage. Any short PDF states its selection and points to the complete workbook. |
| P0 | Run and rehearse a permitted real DPR package on the intended API build. | Confirm the run ID, file roles, actual populated branches, and selected review state. The recorded environment supports the full overview route. The previous check found API 2.2.0 on port 8000, while this checkout declares 2.3.0. |
| P1 | Add jump links for related findings, plus alternate grouping by document or chainage where it helps. | Each alternate view opens the same finding IDs and preserves the same total for the same filter. |

## Demonstration sequence

1. **Open the run and expand the tree.** Show overall findings, review progress, and coverage. Expand every category with results so the judges see the actual mix across the package. Use the category counts to set the scope of the walkthrough.
2. **Walk the populated branches.** In each branch, show its findings and open the evidence that proves the kind of discrepancy it reports. Use the real run to determine the order. Include schedule-to-report or drawing comparisons, chainage or intervals, and BOQ or cost work wherever the package produces verified findings. Show an authority or revision issue if present and supported.
3. **Let judges choose the next leaf.** Open the issue they select, jump to both sources, explain the comparison, and return to the same branch. Search by document, station, or finding ID during questions. The complete tree and workbook support inspecting every remaining finding after the guided walk.
4. **Show how uncertainty and review are handled.** Open Coverage, explain an actual unresolved item with its reason, and record a justified officer decision. Reopen the selected finding and show the updated branch count or status.
5. **Hand over the complete record.** Open the full workbook grouped by issue category, with the same finding IDs as the tree. Show a concise draft letter or index keyed to the full record. Keep the approved local run available for self-directed exploration whenever the presentation setup permits.

## Recording checks

- Use actual severities, verdicts and counts from the approved run. Cover every populated category, and be ready to open any individual finding. The owner handles restricted DPR material on their machine.
- Rehearse the tree at presentation resolution and at the full finding count. Have the completed run and authorized exports available locally for a reliable handoff.
- Keep the generated QA package for regression tests. Use real, permitted evidence for the judging demonstration and submission artifacts.
- Check all submission components against the [notice map](NOTICE-MAP.md) and use the [setup instructions](../README.md) for the local API and UI.
