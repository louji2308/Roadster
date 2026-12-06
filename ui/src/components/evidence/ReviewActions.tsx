import { useState } from 'react';
import { reviewFinding } from '../../api/client';
import type { Review } from '../../api/types';
import { Button } from '../kit';

type ReasonCode = NonNullable<Review['reason_code']>;
type Verdict = 'CONFIRMED' | 'NOT_USEFUL';

const REASONS: { code: ReasonCode; label: string }[] = [
  { code: 'WRONG_VALUE_READ', label: 'Wrong value read' },
  { code: 'LEGIT_DIFFERENCE', label: 'Legitimate difference' },
  { code: 'WRONG_GOVERNING_SOURCE', label: 'Wrong governing source' },
  { code: 'SUPERSEDED_PROVISION', label: 'Superseded provision' },
  { code: 'DUPLICATE', label: 'Duplicate' },
  { code: 'OUT_OF_SCOPE', label: 'Out of scope' },
  { code: 'OTHER', label: 'Other' },
];

const STATUS_LABEL: Record<string, string> = {
  OPEN: 'Open',
  CONFIRMED: 'Confirmed',
  NOT_USEFUL: 'Not useful',
  RESOLVED: 'Resolved',
  FOLLOW_UP: 'Follow up',
};

export interface ReviewActionsProps {
  findingId: string;
  initialStatus?: string | null;
  disabled?: boolean;
  disabledReason?: string;
}

export function ReviewActions({ findingId, initialStatus, disabled = false, disabledReason }: ReviewActionsProps) {
  const [officer, setOfficer] = useState('');
  const [reason, setReason] = useState<ReasonCode | ''>('');
  const [remarks, setRemarks] = useState('');
  const [staged, setStaged] = useState<Verdict | null>(null);
  const [status, setStatus] = useState<string>(initialStatus ?? 'OPEN');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  function stage(verdict: Verdict) {
    setError(null);
    setMessage(null);
    setStaged(verdict);
    if (verdict === 'NOT_USEFUL' && !reason) {
      setError('Choose a reason before marking the finding not useful.');
      return;
    }
    setMessage(`Verdict staged: ${STATUS_LABEL[verdict]}. Save review to record it.`);
  }

  async function save() {
    setError(null);
    setMessage(null);
    if (!staged) {
      setError('Choose Confirm finding or Not useful first.');
      return;
    }
    if (staged === 'NOT_USEFUL' && !reason) {
      setError('Choose a reason before marking the finding not useful.');
      return;
    }
    setBusy(true);
    try {
      await reviewFinding({
        finding_id: findingId,
        officer: officer.trim(),
        status: staged,
        reason_code: staged === 'NOT_USEFUL' && reason ? reason : null,
        remarks: remarks.trim() || null,
        ts: new Date().toISOString(),
      });
      setStatus(staged);
      setStaged(null);
      setMessage(`Recorded: ${STATUS_LABEL[staged]}.`);
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Review could not be saved.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="review-actions">
      <h3 className="state-panel__title">Officer review</h3>
      {disabled && <p className="muted small">{disabledReason ?? 'Review is unavailable for this item.'}</p>}
      {!disabled && <p>Review status: {STATUS_LABEL[status] ?? status}</p>}
      <div className="filter-group">
        <label htmlFor="review-officer">Officer</label>
        <input
          id="review-officer"
          type="text"
          value={officer}
          disabled={disabled}
          onChange={(e) => setOfficer(e.target.value)}
        />
      </div>
      <div className="filter-group">
        <label htmlFor="review-reason">Reason (required for not useful)</label>
        <select
          id="review-reason"
          value={reason}
          disabled={disabled}
          onChange={(e) => setReason(e.target.value as ReasonCode | '')}
        >
          <option value="">No reason</option>
          {REASONS.map((r) => (
            <option key={r.code} value={r.code}>{r.label}</option>
          ))}
        </select>
      </div>
      <div className="filter-group">
        <label htmlFor="review-remarks">Remarks</label>
        <input
          id="review-remarks"
          type="text"
          value={remarks}
          disabled={disabled}
          onChange={(e) => setRemarks(e.target.value)}
        />
      </div>
      <div className="workbench-actions">
        <Button disabled={disabled || busy} onClick={() => stage('CONFIRMED')}>Confirm finding</Button>
        <Button variant="ghost" disabled={disabled || busy} onClick={() => stage('NOT_USEFUL')}>
          Not useful
        </Button>
        <Button variant="filled" disabled={disabled || busy} onClick={save}>Save review</Button>
      </div>
      {message && <p role="status">{message}</p>}
      {error && <p role="alert">{error}</p>}
    </div>
  );
}
