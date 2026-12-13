import { useRef, useState } from 'react';
import type { RefObject } from 'react';
import type { Claim, Finding, ReviewTrailItem } from '../../api/types';
import type { ReviewStatus } from '../../design/tokens';
import { EvidenceCrop } from '../../components/evidence/EvidenceCrop';
import { ReadMethodBadge } from '../../components/evidence/ReadMethodBadge';
import { readMethodOf } from '../../api/readMethod';
import { useDocNames } from '../../api/DocNames';
import { claimLabel, operandLabel, sourceLabel } from '../../api/labels';
import { saveReview } from './findingData';
import { FindingCalculation, isCalculation } from './FindingCalculation';
import { FindingFacts } from './FindingFacts';
import type { HotspotAction } from './route-b/TemplateSheet';
import { NOT_REPORTED, REASON_OPTIONS, reviewLabel } from './route-b/format';
import type { ReasonCode } from './route-b/format';
import { errorMessage } from './route-b/useLoad';

type ReviewedStatus = Exclude<ReviewStatus, 'OPEN'>;

export const REVIEW_ACTIONS: { action: HotspotAction; status: ReviewedStatus; label: string }[] = [
  { action: 'confirm', status: 'CONFIRMED', label: 'Confirm finding' },
  { action: 'followUp', status: 'FOLLOW_UP', label: 'Follow-up' },
  { action: 'notUseful', status: 'NOT_USEFUL', label: 'Not useful' },
  { action: 'resolved', status: 'RESOLVED', label: 'Resolved' },
];

const ACTION_STATUS = Object.fromEntries(REVIEW_ACTIONS.map((item) => [item.action, item.status])) as Record<
  HotspotAction,
  ReviewedStatus
>;

export interface ReviewMessage {
  findingId: string;
  kind: 'status' | 'alert';
  text: string;
}

export interface ReviewForm {
  officerRef: RefObject<HTMLInputElement>;
  reasonRef: RefObject<HTMLSelectElement>;
  officer: string;
  setOfficer: (value: string) => void;
  reason: ReasonCode | '';
  setReason: (value: ReasonCode | '') => void;
  remarks: string;
  setRemarks: (value: string) => void;
  busy: boolean;
  /** The message for this finding only; a message for another finding is not shown. */
  messageFor: (findingId: string) => ReviewMessage | null;
  /** The reason saved with this finding's last "not useful" review, or null. */
  savedReasonFor: (findingId: string) => ReasonCode | null;
  act: (finding: Finding, action: HotspotAction) => Promise<void>;
}

/**
 * Officer, reason, remarks, and saved-status handling for one finding at a time. `onSaved` runs
 * after a successful write so the caller can refresh its status and counts.
 */
export function useFindingReview(onSaved: () => void): ReviewForm {
  const [officer, setOfficer] = useState('');
  const [reason, setReason] = useState<ReasonCode | ''>('');
  const [remarks, setRemarks] = useState('');
  const [saved, setSaved] = useState<{ findingId: string; reason: ReasonCode | null } | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<ReviewMessage | null>(null);
  const officerRef = useRef<HTMLInputElement>(null);
  const reasonRef = useRef<HTMLSelectElement>(null);

  /** Shows why nothing was saved and moves the cursor to the field that needs an answer, scrolling it into view. */
  function refuse(finding: Finding, text: string, field: RefObject<HTMLElement>) {
    setMessage({ findingId: finding.id, kind: 'alert', text });
    field.current?.focus();
    field.current?.scrollIntoView({ block: 'center' });
  }

  async function act(finding: Finding, action: HotspotAction) {
    const status = ACTION_STATUS[action];
    if (action === 'notUseful' && !reason) {
      refuse(finding, 'Choose a reason before marking the finding not useful. Nothing was saved.', reasonRef);
      return;
    }
    if (!officer.trim()) {
      refuse(finding, 'Enter the officer name before saving the review. Nothing was saved.', officerRef);
      return;
    }
    setBusy(true);
    setMessage(null);
    try {
      const chosen = action === 'notUseful' && reason ? reason : undefined;
      await saveReview(finding.id, officer.trim(), status, chosen, remarks);
      setSaved({ findingId: finding.id, reason: chosen ?? null });
      setRemarks('');
      setMessage({ findingId: finding.id, kind: 'status', text: `Saved: ${reviewLabel(status)}. The review is stored through the API.` });
      onSaved();
    } catch (caught) {
      setMessage({ findingId: finding.id, kind: 'alert', text: `Review not saved: ${errorMessage(caught)}` });
    } finally {
      setBusy(false);
    }
  }

  return {
    officerRef,
    reasonRef,
    officer,
    setOfficer,
    reason,
    setReason,
    remarks,
    setRemarks,
    busy,
    messageFor: (findingId) => (message?.findingId === findingId ? message : null),
    savedReasonFor: (findingId) => (saved?.findingId === findingId ? saved.reason : null),
    act,
  };
}

export function EvidenceFigures({ finding, claimsById }: { finding: Finding; claimsById: ReadonlyMap<string, Claim> }) {
  const docNames = useDocNames();
  const calculation = isCalculation(finding);
  if (finding.values.length === 0) {
    return <p className="rb-evidence__note">Extracted values: {NOT_REPORTED}.</p>;
  }
  return (
    <>
      {finding.values.map((value, index) => {
        const claim = claimsById.get(value.claim_id);
        const anchor = claim?.anchor ?? finding.evidence_pair[index];
        const unit = value.unit ? ` ${value.unit}` : '';
        // A calculation labels each operand by its role (amount, quantity, rate); a comparison gives each source its own letter.
        const label = calculation ? operandLabel(claim, index) : sourceLabel(index);
        return (
          <figure key={`${value.claim_id}-${index}`} className="rb-evidence__figure">
            <figcaption>
              <strong>{label}</strong>
              {claim && <span>Claim: {claimLabel(claim, docNames)}</span>}
              <span>Extracted: {value.literal || NOT_REPORTED}{unit}</span>
              <span>Normalised: {value.normalized_decimal ? `${value.normalized_decimal}${unit}` : NOT_REPORTED}</span>
              {anchor && <ReadMethodBadge method={readMethodOf(anchor)} />}
            </figcaption>
            <EvidenceCrop claimId={value.claim_id} label={value.literal} anchor={anchor} />
          </figure>
        );
      })}
    </>
  );
}

export function ReviewControls({
  finding,
  form,
  showBarButtons,
  announce = true,
}: {
  finding: Finding;
  form: ReviewForm;
  showBarButtons: boolean;
  /** False when the page already announces the review message elsewhere. */
  announce?: boolean;
}) {
  const message = form.messageFor(finding.id);
  return (
    <div className="rb-review" role="group" aria-label="Review controls">
      <label>
        Officer
        <input
          ref={form.officerRef}
          value={form.officer}
          aria-invalid={message?.kind === 'alert' && !form.officer.trim() ? true : undefined}
          onChange={(e) => form.setOfficer(e.target.value)}
        />
      </label>
      <label>
        Reason for not useful
        <select ref={form.reasonRef} value={form.reason} onChange={(e) => form.setReason(e.target.value as ReasonCode | '')}>
          <option value="">Choose a reason</option>
          {REASON_OPTIONS.map((option) => (
            <option key={option.code} value={option.code}>{option.label}</option>
          ))}
        </select>
      </label>
      <label>
        Remarks
        <textarea rows={2} value={form.remarks} onChange={(e) => form.setRemarks(e.target.value)} />
      </label>
      {showBarButtons &&
        REVIEW_ACTIONS.map((item) => (
          <button key={item.action} type="button" disabled={form.busy} onClick={() => form.act(finding, item.action)}>
            {item.label}
          </button>
        ))}
      <p className="rb-review__message" role={announce ? (message?.kind === 'alert' ? 'alert' : 'status') : undefined}>
        {message?.text ?? ''}
      </p>
    </div>
  );
}

export interface FindingPanelProps {
  finding: Finding;
  status: ReviewStatus;
  /** The finding's saved review with its officer and time; null when it has none or the API has no review trail. */
  review?: ReviewTrailItem | null;
  claimsById: ReadonlyMap<string, Claim>;
  form: ReviewForm;
  showBarButtons: boolean;
  announce?: boolean;
}

/**
 * The selected finding's body: calculation (when it is one), source cards with crops fetched for
 * this finding only, facts, and the review controls. Used by the tree and by the direct finding page.
 */
export function FindingPanel({ finding, status, review = null, claimsById, form, showBarButtons, announce = true }: FindingPanelProps) {
  return (
    <>
      {isCalculation(finding) && <FindingCalculation finding={finding} claimsById={claimsById} />}
      <section className="rb-evidence" aria-label="Evidence pages">
        <h2>Evidence pages</h2>
        <EvidenceFigures finding={finding} claimsById={claimsById} />
      </section>
      <FindingFacts finding={finding} status={status} review={review} />
      <ReviewControls finding={finding} form={form} showBarButtons={showBarButtons} announce={announce} />
    </>
  );
}
