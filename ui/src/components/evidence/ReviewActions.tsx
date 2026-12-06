import { useState } from 'react';
import { reviewFinding } from '../../api/client';
import type { Review } from '../../api/types';
import { Button } from '../kit';

type ReasonCode = NonNullable<Review['reason_code']>;

const REASONS: { code: ReasonCode; label: string }[] = [
  { code: 'WRONG_VALUE_READ', label: 'Wrong value read' },
  { code: 'LEGIT_DIFFERENCE', label: 'Legitimate difference' },
  { code: 'WRONG_GOVERNING_SOURCE', label: 'Wrong governing source' },
  { code: 'SUPERSEDED_PROVISION', label: 'Superseded provision' },
  { code: 'DUPLICATE', label: 'Duplicate' },
  { code: 'OUT_OF_SCOPE', label: 'Out of scope' },
  { code: 'OTHER', label: 'Other' },
];

export interface ReviewActionsProps {
  findingId: string;
  disabled?: boolean;
  disabledReason?: string;
}

export function ReviewActions({ findingId, disabled = false, disabledReason }: ReviewActionsProps) {
  const [officer, setOfficer] = useState('');
  const [reason, setReason] = useState<ReasonCode | ''>('');
  const [remarks, setRemarks] = useState('');
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<string | null>(null);
  const [error, setError] = useState<string | null>(null);

  async function submit(status: 'CONFIRMED' | 'NOT_USEFUL') {
    setError(null);
    setMessage(null);
    if (!officer.trim()) {
      setError('Enter the officer name before recording a review.');
      return;
    }
    if (status === 'NOT_USEFUL' && !reason) {
      setError('Choose a reason before marking the finding not useful.');
      return;
    }
    setBusy(true);
    try {
      await reviewFinding({
        finding_id: findingId,
        officer: officer.trim(),
        status,
        reason_code: status === 'NOT_USEFUL' && reason ? reason : null,
        remarks: remarks.trim() || null,
        ts: new Date().toISOString(),
      });
      setMessage(status === 'CONFIRMED' ? 'Recorded: confirmed by officer.' : 'Recorded: marked not useful.');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Review could not be saved.');
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="review-actions" aria-labelledby="review-actions-title">
      <h3 id="review-actions-title" className="state-panel__title">Officer review</h3>
      {disabled && <p className="muted small">{disabledReason ?? 'Review is unavailable for this item.'}</p>}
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
        <Button disabled={disabled || busy} onClick={() => submit('CONFIRMED')}>Confirm finding</Button>
        <Button variant="ghost" disabled={disabled || busy} onClick={() => submit('NOT_USEFUL')}>
          Not useful
        </Button>
      </div>
      {message && <p role="status">{message}</p>}
      {error && <p role="alert">{error}</p>}
    </section>
  );
}
