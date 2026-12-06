import type { Severity, Verdict } from '../../design/tokens';
import { SEVERITY_LABEL, VERDICT_LABEL } from '../../design/tokens';

const SEVERITY_CLASS: Record<Severity, string> = {
  CRITICAL: 'badge--severity-critical',
  MAJOR: 'badge--severity-major',
  MINOR: 'badge--severity-minor',
  ADVISORY: 'badge--severity-advisory',
};

const VERDICT_CLASS: Record<Verdict, string> = {
  CONFLICT: 'badge--verdict-conflict',
  NON_COMPLIANT: 'badge--verdict-non-compliant',
  LEGITIMATE_DIFFERENCE: 'badge--verdict-legitimate',
  INCONCLUSIVE: 'badge--verdict-inconclusive',
  AUTHORITY_CONFLICT: 'badge--verdict-authority-conflict',
  VERIFIED: 'badge--verdict-verified',
};

function CodeIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2.4">
      <path d="M8 6 2 12l6 6M16 6l6 6-6 6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

function CheckIcon() {
  return (
    <svg viewBox="0 0 24 24" aria-hidden="true" fill="none" stroke="currentColor" strokeWidth="2.6">
      <path d="m4 12 5 5L20 6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  );
}

export function SeverityBadge({ severity }: { severity: Severity }) {
  return (
    <span className={`badge ${SEVERITY_CLASS[severity]}`} data-severity={severity}>
      {SEVERITY_LABEL[severity]}
    </span>
  );
}

export function VerdictBadge({ verdict }: { verdict: Verdict }) {
  const icon = verdict === 'NON_COMPLIANT' ? <CodeIcon /> : verdict === 'VERIFIED' ? <CheckIcon /> : null;
  return (
    <span className={`badge ${VERDICT_CLASS[verdict]}`} data-verdict={verdict}>
      {icon && <span className="badge__icon">{icon}</span>}
      {VERDICT_LABEL[verdict]}
    </span>
  );
}
