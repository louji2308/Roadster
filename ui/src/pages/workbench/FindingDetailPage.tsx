import { useState } from 'react';
import { useParams, useSearchParams, Link } from 'react-router-dom';
import { exportUrl } from '../../api/client';
import type { Finding } from '../../api/types';
import type { ReviewStatus } from '../../design/tokens';
import { StatePanel } from '../../components/kit';
import { EvidenceCrop } from '../../components/evidence/EvidenceCrop';
import { ReadMethodBadge } from '../../components/evidence/ReadMethodBadge';
import { readMethodOf } from '../../api/readMethod';
import { loadFindingScreen, saveReview } from './findingData';
import type { FindingScreenData } from './findingData';
import { FindingFacts } from './FindingFacts';
import { TemplateSheet } from './route-b/TemplateSheet';
import type { HotspotAction } from './route-b/TemplateSheet';
import { findingSheetFor } from './route-b/findingSheets';
import { MACHINE_GENERATED_BAND, NOT_REPORTED, REASON_OPTIONS, reviewLabel, shortId } from './route-b/format';
import type { ReasonCode } from './route-b/format';
import { errorMessage, useLoad } from './route-b/useLoad';

export interface FindingDetailPageProps {
  findingId?: string;
}

const ACTIONS: { action: HotspotAction; status: Exclude<ReviewStatus, 'OPEN'>; label: string }[] = [
  { action: 'confirm', status: 'CONFIRMED', label: 'Confirm finding' },
  { action: 'followUp', status: 'FOLLOW_UP', label: 'Follow-up' },
  { action: 'notUseful', status: 'NOT_USEFUL', label: 'Not useful' },
  { action: 'resolved', status: 'RESOLVED', label: 'Resolved' },
];

const ACTION_STATUS = Object.fromEntries(ACTIONS.map((item) => [item.action, item.status])) as Record<
  HotspotAction,
  Exclude<ReviewStatus, 'OPEN'>
>;

const SHEETS_WITH_ARTWORK_ACTIONS = [11, 12];

function sheetFor(screen: FindingScreenData): number {
  switch (screen.status) {
    case 'CONFIRMED':
      return 12;
    case 'FOLLOW_UP':
      return 24;
    case 'NOT_USEFUL':
      return 25;
    case 'RESOLVED':
      return 26;
    default:
      break;
  }
  switch (screen.finding.verdict) {
    case 'LEGITIMATE_DIFFERENCE':
      return 14;
    case 'AUTHORITY_CONFLICT':
      return 15;
    default:
      return 11;
  }
}

function EvidenceFigures({ finding, screen }: { finding: Finding; screen: FindingScreenData }) {
  if (finding.values.length === 0) {
    return <p className="rb-evidence__note">Extracted values: {NOT_REPORTED}.</p>;
  }
  return (
    <>
      {finding.values.map((value, index) => {
        const anchor = screen.claimsById.get(value.claim_id)?.anchor ?? finding.evidence_pair[index];
        const unit = value.unit ? ` ${value.unit}` : '';
        return (
          <figure key={`${value.claim_id}-${index}`} className="rb-evidence__figure">
            <figcaption>
              <strong>{index === 0 ? 'Source A' : 'Source B'}</strong>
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

export function FindingDetailPage({ findingId }: FindingDetailPageProps) {
  const params = useParams<{ id: string }>();
  const [search] = useSearchParams();
  const id = findingId ?? params.id ?? '';
  const view = search.get('view');
  const state = useLoad(() => loadFindingScreen(id), id);
  const [officer, setOfficer] = useState('');
  const [reason, setReason] = useState<ReasonCode | ''>('');
  const [remarks, setRemarks] = useState('');
  const [saved, setSaved] = useState<{ findingId: string; reason: ReasonCode | null } | null>(null);
  const [busy, setBusy] = useState(false);
  const [message, setMessage] = useState<{ kind: 'status' | 'alert'; text: string } | null>(null);

  const screen = state.data;

  if (screen === undefined) {
    if (state.error) {
      return (
        <section className="rb-page">
          <section className="rb-state rb-state--alert" role="alert">
            <h2>Finding unavailable</h2>
            <p>{state.error}</p>
            <div>
              <button type="button" onClick={state.reload}>Try again</button>
            </div>
            <Link to="/workbench">Back to register</Link>
          </section>
        </section>
      );
    }
    return (
      <section className="rb-page">
        <StatePanel kind="loading" title="Loading finding" text="Reading the evidence pair." />
      </section>
    );
  }

  if (screen === null) {
    return (
      <section className="rb-page">
        <StatePanel kind="empty" title="No project loaded" text="Import a project from Intake, then run the check." />
      </section>
    );
  }

  const finding: Finding = screen.finding;
  const sheet = view === 'evidence' ? 13 : view === 'refutation' ? 30 : sheetFor(screen);
  const reasonOfSaved = saved?.findingId === finding.id ? saved.reason : null;
  const reasonLabel = reasonOfSaved ? REASON_OPTIONS.find((option) => option.code === reasonOfSaved)?.label ?? null : null;
  const result = findingSheetFor(sheet, screen, {
    exportHref: exportUrl(screen.project.id, 'letter'),
    reasonLabel,
  });
  const showBarButtons = !SHEETS_WITH_ARTWORK_ACTIONS.includes(sheet);

  async function act(action: HotspotAction) {
    const status = ACTION_STATUS[action];
    if (action === 'notUseful' && !reason) {
      setMessage({ kind: 'alert', text: 'Choose a reason before marking the finding not useful.' });
      return;
    }
    if (!officer.trim()) {
      setMessage({ kind: 'alert', text: 'Enter the officer name before saving the review.' });
      return;
    }
    setBusy(true);
    setMessage(null);
    try {
      const chosen = action === 'notUseful' && reason ? reason : undefined;
      await saveReview(finding.id, officer.trim(), status, chosen, remarks);
      setSaved({ findingId: finding.id, reason: chosen ?? null });
      setRemarks('');
      setMessage({ kind: 'status', text: `Saved: ${reviewLabel(status)}. The review is stored through the API.` });
      state.reload();
    } catch (caught) {
      setMessage({ kind: 'alert', text: `Review not saved: ${errorMessage(caught)}` });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="rb-page" aria-labelledby="finding-title">
      <h1 id="finding-title" className="rb-sr-only">Finding {shortId(finding.id)} {finding.rule_id}</h1>
      <div className="rb-banner" role="note">
        <span>{MACHINE_GENERATED_BAND}</span>
        <span>Data mode {screen.mode}</span>
      </div>

      {state.stale && (
        <p className="rb-notice" role="status">
          Showing the last loaded finding. The refresh failed: {state.error}{' '}
          <button type="button" onClick={state.reload}>Try again</button>
        </p>
      )}

      <TemplateSheet
        sheet={sheet}
        copy={result.copy}
        hotspots={result.hotspots}
        overlay={result.overlay}
        cuts={result.cuts}
        onAction={act}
      />

      <section className="rb-evidence" aria-label="Evidence pages">
        <h2>Evidence pages</h2>
        <EvidenceFigures finding={finding} screen={screen} />
      </section>

      <FindingFacts finding={finding} status={screen.status} />

      <div className="rb-review" role="group" aria-label="Review controls">
        <label>
          Officer
          <input value={officer} onChange={(e) => setOfficer(e.target.value)} />
        </label>
        <label>
          Reason for not useful
          <select value={reason} onChange={(e) => setReason(e.target.value as ReasonCode | '')}>
            <option value="">Choose a reason</option>
            {REASON_OPTIONS.map((option) => (
              <option key={option.code} value={option.code}>{option.label}</option>
            ))}
          </select>
        </label>
        <label>
          Remarks
          <textarea rows={2} value={remarks} onChange={(e) => setRemarks(e.target.value)} />
        </label>
        {showBarButtons &&
          ACTIONS.map((item) => (
            <button key={item.action} type="button" disabled={busy} onClick={() => act(item.action)}>
              {item.label}
            </button>
          ))}
        <p className="rb-review__message" role={message?.kind === 'alert' ? 'alert' : 'status'}>
          {message?.text ?? ''}
        </p>
      </div>
    </section>
  );
}

export default FindingDetailPage;
