import { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import type { Finding } from '../../api/types';
import { useReadable } from '../../api/DocNames';
import type { ReviewStatus } from '../../design/tokens';
import { NOT_REPORTED, reviewLabel, severityLabel, shortId } from './route-b/format';
import {
  familyKeyOf,
  groupIdOf,
  statusOf,
  type FindingTree,
  type TreeCounts,
} from './findingTree';
import './findingsTree.css';

export interface FindingsTreeProps {
  tree: FindingTree;
  statusById: ReadonlyMap<string, ReviewStatus>;
  /** The selected finding, from the URL, whether or not the current filters show it. */
  selected: Finding | null;
  /** True when any filter is active, so visible counts differ from run totals. */
  filtered: boolean;
}

const groupKey = (id: string) => `g:${id}`;
const familyRowKey = (branchId: string, family: string) => `f:${branchId}:${family}`;

function countsText(counts: TreeCounts, filtered: boolean): string {
  const parts = [`${counts.total} ${counts.total === 1 ? 'finding' : 'findings'}`, `${counts.open} open`, `${counts.followUp} follow-up`];
  if (filtered) parts.push(`${counts.shown} shown`);
  return parts.join(' · ');
}

/**
 * The findings tree: branch, then rule family, then finding. Branches and families are native
 * disclosures, leaves are links to /workbench?finding=<id>. Every branch opens by default; a
 * collapsed one stays collapsed until the reviewer opens it or a selection inside it is made.
 */
export function FindingsTree({ tree, statusById, selected, filtered }: FindingsTreeProps) {
  const readable = useReadable();
  const [collapsed, setCollapsed] = useState<ReadonlySet<string>>(() => new Set());
  const selectedId = selected?.id ?? null;

  // Opening a selection expands its branch and its rule family.
  useEffect(() => {
    if (!selected) return;
    const keys = [groupKey(groupIdOf(selected)), familyRowKey(groupIdOf(selected), familyKeyOf(selected))];
    setCollapsed((previous) => {
      if (!keys.some((key) => previous.has(key))) return previous;
      const next = new Set(previous);
      keys.forEach((key) => next.delete(key));
      return next;
    });
    // Runs on a change of selection only, so a refresh of the same selection keeps the reviewer's own open and closed state.
  }, [selectedId]);

  function setOpen(key: string, open: boolean) {
    setCollapsed((previous) => {
      if (previous.has(key) === !open) return previous;
      const next = new Set(previous);
      if (open) next.delete(key);
      else next.add(key);
      return next;
    });
  }

  if (tree.branches.length === 0) return null;

  return (
    <div className="ftree" aria-label="Findings by issue area">
      {tree.branches.map((branch) => {
        const gKey = groupKey(branch.id);
        return (
          <details
            key={branch.id}
            className="ftree__branch"
            data-branch={branch.id}
            open={!collapsed.has(gKey)}
            onToggle={(event) => setOpen(gKey, event.currentTarget.open)}
          >
            <summary className="ftree__summary">
              <span className="ftree__label">{branch.label}</span>
              <span className="ftree__counts">{countsText(branch, filtered)}</span>
            </summary>
            <div className="ftree__families">
              {branch.families.map((family) => {
                const fKey = familyRowKey(branch.id, family.key);
                return (
                  <details
                    key={family.key || '(none)'}
                    className="ftree__family"
                    data-family={family.key}
                    open={!collapsed.has(fKey)}
                    onToggle={(event) => setOpen(fKey, event.currentTarget.open)}
                  >
                    <summary className="ftree__summary ftree__summary--family">
                      <span className="ftree__label">{family.label}</span>
                      <span className="ftree__counts">{countsText(family, filtered)}</span>
                    </summary>
                    {family.findings.length === 0 ? (
                      <p className="ftree__none">No findings in this rule match the current filters.</p>
                    ) : (
                      <ol className="ftree__leaves">
                        {family.findings.map((finding) => {
                          const isSelected = finding.id === selectedId;
                          return (
                            <li key={finding.id} className="ftree__leaf-item">
                              <Link
                                className="ftree__leaf"
                                to={`/workbench?finding=${encodeURIComponent(finding.id)}`}
                                aria-current={isSelected ? 'true' : undefined}
                                aria-label={`Open finding ${shortId(finding.id)} ${finding.rule_id}`}
                                data-finding-id={finding.id}
                              >
                                <span className="ftree__leaf-id">{shortId(finding.id)}</span>
                                <span className="ftree__leaf-text">{finding.observation_text ? readable(finding.observation_text) : NOT_REPORTED}</span>
                                <span className="ftree__leaf-meta">
                                  {severityLabel(finding.severity)} · {reviewLabel(statusOf(finding, statusById))}
                                </span>
                              </Link>
                            </li>
                          );
                        })}
                      </ol>
                    )}
                  </details>
                );
              })}
            </div>
          </details>
        );
      })}
    </div>
  );
}
