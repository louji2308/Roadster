import type { Severity } from '../../design/tokens';

export const DEMOTE_AFTER = 6;

export interface RuleState {
  id: string;
  title: string;
  baseTier: Severity;
  open: number;
  notUseful: number;
  demoted: boolean;
  log: string[];
}

export function effectiveTier(rule: RuleState): Severity {
  return rule.demoted ? 'ADVISORY' : rule.baseTier;
}

export function markNotUseful(rules: RuleState[], id: string, at: string): RuleState[] {
  return rules.map((rule) => {
    if (rule.id !== id || rule.demoted) return rule;
    const notUseful = rule.notUseful + 1;
    const demoted = notUseful >= DEMOTE_AFTER;
    const entry = demoted
      ? `${at} | ${rule.id} | DEMOTED to ADVISORY after ${notUseful} not-useful marks`
      : `${at} | ${rule.id} | not-useful mark ${notUseful} of ${DEMOTE_AFTER}`;
    return { ...rule, notUseful, demoted, log: [...rule.log, entry] };
  });
}

export function restoreRule(rules: RuleState[], id: string, at: string): RuleState[] {
  return rules.map((rule) =>
    rule.id === id
      ? { ...rule, demoted: false, notUseful: 0, log: [...rule.log, `${at} | ${rule.id} | restored to ${rule.baseTier}`] }
      : rule,
  );
}

export function queueCounts(rules: RuleState[]): Record<Severity, number> {
  const counts: Record<Severity, number> = { CRITICAL: 0, MAJOR: 0, MINOR: 0, ADVISORY: 0 };
  for (const rule of rules) counts[effectiveTier(rule)] += rule.open;
  return counts;
}
