import { useState } from 'react';
import { Button, Card, SeverityBadge, StampBand, Watermark } from '../../components/kit';
import { SEVERITIES, type Severity } from '../../design/tokens';
import {
  DEMOTE_AFTER,
  effectiveTier,
  markNotUseful,
  queueCounts,
  restoreRule,
  type RuleState,
} from './circuit';

export const SYNTHETIC_RULES: RuleState[] = [
  { id: 'SYN-UI-RULE-01', title: 'Schedule value matches chapter statement', baseTier: 'MAJOR', open: 4, notUseful: 0, demoted: false, log: [] },
  { id: 'SYN-UI-RULE-02', title: 'Clause 1.3 arithmetic on quantities', baseTier: 'CRITICAL', open: 2, notUseful: 0, demoted: false, log: [] },
  { id: 'SYN-UI-RULE-03', title: 'Numerals against words', baseTier: 'MINOR', open: 3, notUseful: 0, demoted: false, log: [] },
  { id: 'SYN-UI-RULE-04', title: 'Chainage span grammar', baseTier: 'ADVISORY', open: 1, notUseful: 0, demoted: false, log: [] },
];

function stamp(): string {
  return new Date().toISOString().slice(11, 19);
}

export function RulesPage() {
  const [rules, setRules] = useState<RuleState[]>(SYNTHETIC_RULES);
  const counts = queueCounts(rules);

  return (
    <main className="rules-page">
      <StampBand />
      <h1 className="display-title">Rules</h1>
      <p>
        A rule that officers mark not useful {DEMOTE_AFTER} times is demoted to ADVISORY automatically. Every change is logged.
      </p>
      <Watermark mode="SYNTHETIC" />
      <p className="tnum" data-testid="queue-counts">
        Queue: {SEVERITIES.map((s: Severity) => `${s} ${counts[s]}`).join(' · ')}
      </p>
      {rules.map((rule) => (
        <Card
          key={rule.id}
          eyebrow={rule.id}
          title={rule.title}
          tone={rule.demoted ? 'gray' : 'paper'}
          size="sm"
          footnote={`Not useful: ${rule.notUseful} of ${DEMOTE_AFTER}`}
        >
          <div className="kit-stack" data-rule={rule.id} data-demoted={rule.demoted ? 'true' : 'false'}>
            <span>
              Base <SeverityBadge severity={rule.baseTier} /> · Effective{' '}
              <SeverityBadge severity={effectiveTier(rule)} />
            </span>
            <span className="tnum">Open findings: {rule.open}</span>
            <div className="kit-row">
              <Button
                variant="ghost"
                size="sm"
                disabled={rule.demoted}
                onClick={() => setRules((prev) => markNotUseful(prev, rule.id, stamp()))}
              >
                Not useful
              </Button>
              {rule.demoted && (
                <Button size="sm" onClick={() => setRules((prev) => restoreRule(prev, rule.id, stamp()))}>
                  Restore
                </Button>
              )}
            </div>
            {rule.log.length > 0 && (
              <ol className="rule-log">
                {rule.log.map((line, index) => (
                  <li key={`${rule.id}-${index}`}>{line}</li>
                ))}
              </ol>
            )}
          </div>
        </Card>
      ))}
    </main>
  );
}
