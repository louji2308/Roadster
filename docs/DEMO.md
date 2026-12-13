# Roadster final product and hackathon flow

## The product in one minute

An officer uploads a highway DPR package, checks how the files are classified, and clicks **Start reading**. Roadster reads the files locally, saves the values with their page or cell locations, and runs its checks. It records findings that need review and explains which checks it could not finish. The officer explores the findings in a tree, opens the evidence, records a decision, and exports the review.

```text
Upload DPR package
  → Confirm document types
  → Start reading
  → Read files and record unread material
  → Save values with their source pages or cells
  → Match related records and run checks
  → Challenge possible false alarms and save the run
  → Explore every finding and coverage gap
  → Record officer decisions
  → Export the workbook and draft letter
```

The findings tree is the improvement to the review experience. It uses the observations and coverage records the existing pipeline produces.

## What we have and what we improve

| What works today | How we use it in the final product |
| --- | --- |
| **Intake and processing.** Upload, file-type confirmation, and run progress work today. | Keep the same screens and job flow. Give the completed run a clear **Explore findings** entry point. |
| **Reading, matching, checks, and refutation.** The local pipeline already reads supported inputs, matches source records, runs comparisons, and records findings and abstentions. | Keep the pipeline and saved runs. Build the tree from those real results and correct any evidence that misrepresents a calculation. |
| **Workbench and finding detail.** The register supports search and filters. The detail screen already presents evidence and saves officer reviews. | Keep the register as a list view. Open the tree as the main view and reuse the detail and review components as the panel beside it. Preserve direct links to individual findings. |
| **Coverage, document inventory, rule details, and structure matrix.** These views already explain checks and specific cross-document relationships. | Link to them from the tree and run summary. Use the structure matrix where it helps explain a structure comparison. |
| **PDF and XLSX downloads.** The downloads use stored findings and review status. | Keep the full workbook and the existing PDF download. Match their finding IDs and evidence to the tree. A shorter selected PDF can be added after the complete record is reliable. |

The current browser rehearsal passed upload, review persistence, and both downloads on a generated test package. That package exercised one chainage-length conflict. The findings tree and a rehearsal across the real package's populated branches are still planned. The live API on port 8000 reported contract 2.2.0 during the latest check. The current checkout uses 2.3.0 for the detailed run overview.

## What the final screen looks like

```text
Project     Completed run     Pages read / total     Findings     Open reviews
Search           Category     Verdict     Severity     Document     Review status

FINDINGS TREE                              SELECTED FINDING
├─ Document disagreements                  Issue and location
│  ├─ Dimensions and widths                Severity · verdict · review status
│  │  └─ Open an actual finding
│  └─ Governing source or revision          Source A              Source B
├─ Chainage and schedules                  Page / cell           Page / cell
├─ Structures and counts                   Marked evidence       Marked evidence
├─ Quantities, costs, and workbooks
├─ Other findings in this run              Values or calculation
└─ Coverage                               Why Roadster raised it
   ├─ Unresolved checks                   Suggested action and review controls
   └─ Unread or unassessed material

List view     Document details     Coverage     Structure matrix     Rules     Exports
```

- **Left side.** Open an issue area, open a rule, and pick a finding. Branch counts come from the run. Every finding has one place in the tree. Search and filters help locate an item. Rules without a category appear under Other findings. The same item can be opened by its existing direct link.
- **Right side.** Show what disagrees, where it came from, which source applies or why that is unclear, and the suggested action. The reviewer can confirm, flag for follow-up, mark not useful, or resolve the issue using the existing controls. Keep the tree, search, and selection in place while they inspect the source and return.
- **Coverage.** Show unread pages and unresolved checks with their reasons. Keep the coverage totals distinct from the findings total. An inconclusive finding keeps its verdict and remains reachable in its finding branch.

For example, a road-length finding should show the stated length beside the length calculated from the start and end chainages, with references to both source statements. The current test run detects this issue, but its detail can show the start chainage as the second value. Correct the detail and export together so the reviewer sees the same comparison everywhere.

## Build order

| Order | Work | How we know it is ready |
| --- | --- | --- |
| 1 | Run the current build with the matching local API. Verify Intake, processing, stored results, reviews, and exports on one test run. | The overview opens on the intended API and all screens point to the same run. |
| 2 | Fix the evidence presentation before placing it in the tree. Start with derived length and check other multi-input findings. | Every shown comparison uses the right values or calculation. The detail, workbook, and PDF point to the same evidence. |
| 3 | Add the tree beside the existing detail panel. Group by issue area, then rule, then finding. | Every finding ID in the run appears once in the tree. Selecting any item opens its evidence. Search, filters, the list view, and direct links still work. An item stays selected after a review is saved. |
| 4 | Connect Coverage and exports to the same run and verify the counts. | Tree totals and workbook findings reconcile by ID. Coverage identifies unread pages and unresolved checks with their reasons. The first screen shows the tree and evidence panel at presentation size. |
| 5 | Rehearse with a permitted real DPR package. The owner checks the sources and decisions for the findings in the judging run. | Every populated branch is ready to present, and the judges can choose any individual finding and trace it to evidence and the export. |

## How to demonstrate it

1. **Upload.** Show the package on Intake, confirm the file types, and click **Start reading**. Explain the processing steps in one sentence. If using a pre-completed run during the presentation, identify it as the completed run of that same package.
2. **Explore all findings.** Open the completed Workbench and expand every populated branch. Show the actual counts and the kinds of issues found across the package, including issues beyond structures where the results support them.
3. **Let the judges choose.** Open any finding they choose. Show the exact source pages or cells, the values or calculation, and why Roadster raised it. Keep the full tree available so they can open the next finding themselves.
4. **Show Coverage and review.** Open a real unresolved check or unread page and explain the reason. Save an officer decision on a supported observation and reopen it to show that the decision persisted.
5. **Export the record.** Open the full workbook and locate the same finding ID. Show how the draft letter points to the evidence and action. Leave the complete tree available for further exploration in the authorized demo setting.

Use the run's actual findings, severities, and coverage. The owner handles restricted material on their own machine. Keep generated inputs for tests. Show any accuracy figure with its reviewed denominator and describe recall as unmeasured until an independently labelled set exists. See the [hackathon notice](Hackathon%20Notice.pdf), [submission checklist](NOTICE-MAP.md), and [local setup instructions](../README.md).
