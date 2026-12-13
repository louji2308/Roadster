import { useState } from 'react';
import { getAbstentions, getOverview } from '../../api/client';
import type { AbstentionRecord, AbstentionsResponse } from '../../api/types';
import { EvidenceCrop } from '../../components/evidence/EvidenceCrop';
import { StatePanel } from '../../components/kit';
import { plural, useProjectResource } from './useProjectResource';
import './abstentions.css';

// GROUPING-START
export interface AbstentionReasonGroup {
  reason: string;
  items: AbstentionRecord[];
  docIds: string[];
}

export interface AbstentionRuleGroup {
  ruleId: string;
  count: number;
  reasons: AbstentionReasonGroup[];
}

function compareText(a: string, b: string): number {
  return a < b ? -1 : a > b ? 1 : 0;
}

function uniqueSorted(values: string[]): string[] {
  return [...new Set(values)].sort(compareText);
}

/** Groups the stored abstention records by rule, then by identical reason. Order is by text, so it is stable. */
export function groupAbstentions(items: AbstentionRecord[]): AbstentionRuleGroup[] {
  const rules = new Map<string, Map<string, AbstentionRecord[]>>();
  for (const item of items) {
    let reasons = rules.get(item.rule_id);
    if (!reasons) {
      reasons = new Map();
      rules.set(item.rule_id, reasons);
    }
    const bucket = reasons.get(item.reason);
    if (bucket) {
      bucket.push(item);
    } else {
      reasons.set(item.reason, [item]);
    }
  }
  return [...rules.entries()]
    .sort(([a], [b]) => compareText(a, b))
    .map(([ruleId, reasons]) => {
      const reasonGroups: AbstentionReasonGroup[] = [...reasons.entries()]
        .sort(([a], [b]) => compareText(a, b))
        .map(([reason, group]) => ({
          reason,
          items: group,
          docIds: uniqueSorted(group.flatMap((item) => item.doc_ids)),
        }));
      return {
        ruleId,
        count: reasonGroups.reduce((sum, group) => sum + group.items.length, 0),
        reasons: reasonGroups,
      };
    });
}
// GROUPING-END

interface AbstentionScreen {
  abstentions: AbstentionsResponse;
  labels: Map<string, string>;
  labelsUnavailable: boolean;
}

/** The abstention record, with document labels from the overview. Labels that cannot be read fall back to ids. */
async function loadAbstentionScreen(projectId: string): Promise<AbstentionScreen> {
  const [abstentions, overview] = await Promise.all([
    getAbstentions(projectId),
    getOverview(projectId).then(
      (value) => value,
      () => null,
    ),
  ]);
  const labels = new Map<string, string>();
  for (const document of overview?.documents ?? []) {
    labels.set(document.doc_id, document.label);
  }
  return { abstentions, labels, labelsUnavailable: overview === null };
}

function labelOf(docId: string, labels: Map<string, string>): string {
  return labels.get(docId) ?? docId;
}

/** The claim ids of one item that the server anchored on a PDF page. Absent in the record means none. */
function pdfClaimIds(item: AbstentionRecord): Set<string> {
  return new Set(item.pdf_claim_ids ?? []);
}

function documentsText(docIds: string[], labels: Map<string, string>): string {
  return docIds.length > 0 ? docIds.map((docId) => labelOf(docId, labels)).join(', ') : 'no document cited';
}

export function AbstentionsPanel() {
  const [resource, retry] = useProjectResource(loadAbstentionScreen);
  return (
    <section className="abstentions" aria-labelledby="abstentions-heading">
      <h3 id="abstentions-heading" className="abstentions-heading">What was not concluded</h3>
      <p className="abstentions-lede">
        An abstention is not a clean result. Each entry is a check that ended without a conclusion, in the engine&apos;s own words.
      </p>
      {resource.state === 'loading' && (
        <StatePanel kind="loading" title="Loading abstentions" text="Reading the abstention record from the server." />
      )}
      {resource.state === 'error' && (
        <StatePanel kind="error" title="Abstentions could not load" text={resource.message} actionLabel="Retry" onAction={retry} />
      )}
      {resource.state === 'not-run' && (
        <StatePanel kind="empty" title="No run yet for this workspace" text="Run the package to produce an abstention record." />
      )}
      {resource.state === 'empty' && (
        <StatePanel kind="empty" title="No abstention record yet" text="Import a package to produce an abstention record." />
      )}
      {resource.state === 'ready' && !resource.data.abstentions.recorded && (
        <StatePanel
          kind="empty"
          title="This run predates abstention records"
          text="The stored run was produced before abstentions were kept, so this panel cannot say whether any check abstained. Run the package again to produce a new record."
        />
      )}
      {resource.state === 'ready' && resource.data.abstentions.recorded && resource.data.abstentions.items.length === 0 && (
        <StatePanel
          kind="empty"
          title="No engine abstained"
          text="The run kept its abstention record and it is empty. This is not a statement that every rule passed; the coverage record lists what was checked."
        />
      )}
      {resource.state === 'ready' && resource.data.abstentions.recorded && resource.data.abstentions.items.length > 0 && (
        <AbstentionList screen={resource.data} />
      )}
    </section>
  );
}

function AbstentionList({ screen }: { screen: AbstentionScreen }) {
  const items = screen.abstentions.items;
  const groups = groupAbstentions(items);
  const labels = screen.labels;
  const [openClaims, setOpenClaims] = useState<Set<string>>(() => new Set());

  function toggleClaim(claimId: string) {
    setOpenClaims((current) => {
      const next = new Set(current);
      if (next.has(claimId)) {
        next.delete(claimId);
      } else {
        next.add(claimId);
      }
      return next;
    });
  }

  return (
    <>
      <p className="abstentions-summary">
        {items.length} {plural(items.length, 'abstention', 'abstentions')} recorded across {groups.length}{' '}
        {plural(groups.length, 'rule', 'rules')}.
      </p>
      {screen.labelsUnavailable && (
        <p className="abstentions-note" role="status">
          Document names could not be read for this run, so document ids are shown.
        </p>
      )}
      {groups.map((rule) => (
        <div key={rule.ruleId} className="abstentions-rule" data-rule={rule.ruleId}>
          <h4 className="abstentions-rule__title">
            <span className="abstentions-rule__id">{rule.ruleId}</span>
            <span className="abstentions-count">
              {rule.count} {plural(rule.count, 'abstention', 'abstentions')}
            </span>
          </h4>
          {rule.reasons.map((group) => (
            <div key={group.reason} className="abstentions-reason">
              <p className="abstentions-reason__text">{group.reason}</p>
              <p className="abstentions-reason__meta">
                {group.items.length} {plural(group.items.length, 'abstention', 'abstentions')} · Documents:{' '}
                {documentsText(group.docIds, labels)}
              </p>
              <ul className="abstentions-items">
                {group.items.map((item, index) => (
                  <li key={index}>
                    <details className="abstentions-item">
                      <summary>
                        {documentsText(item.doc_ids, labels)} · {item.claim_ids.length}{' '}
                        {plural(item.claim_ids.length, 'claim', 'claims')}
                      </summary>
                      <ul className="abstentions-claims">
                        {item.claim_ids.map((claimId, claimIndex) => {
                          // A claim is named by its place in this abstention and its document, never by its internal id.
                          const name = `Claim ${claimIndex + 1} of ${item.claim_ids.length}, ${documentsText(item.doc_ids, labels)}`;
                          // Only claims anchored on a PDF page get a crop button; others are plain text.
                          if (!pdfClaimIds(item).has(claimId)) {
                            return (
                              <li key={claimId}>
                                <span className="abstentions-claim-text">{name} (not on a PDF page, so no page image)</span>
                              </li>
                            );
                          }
                          const open = openClaims.has(claimId);
                          return (
                            <li key={claimId}>
                              <button
                                type="button"
                                className="abstentions-claim"
                                aria-expanded={open}
                                onClick={() => toggleClaim(claimId)}
                              >
                                {name}
                              </button>
                              {open && <EvidenceCrop claimId={claimId} label={name} />}
                            </li>
                          );
                        })}
                      </ul>
                    </details>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      ))}
    </>
  );
}
