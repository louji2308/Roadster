import { Link } from 'react-router-dom';
import type { PackageFile, PackageManifest } from '../../api/types';
import { MODE_SHORT, type ModeLabel } from '../landing/template/chrome';
import { NOT_REPORTED, manifestSummary, type DocType, type IntakeDraft } from './intakeModel';
import { IntakeStep } from './IntakeStep';
import { PackageList } from './PackageList';

interface EntryProps {
  mode: ModeLabel;
  watermark?: 'SYNTHETIC';
  draft: IntakeDraft;
  busy: boolean;
  error: string | null;
}

function codeText(draft: IntakeDraft): string {
  return draft.code.trim() || NOT_REPORTED;
}

function limitsText(draft: IntakeDraft): string {
  return draft.chainage.trim() || NOT_REPORTED;
}

function AlertLine({ error }: { error: string | null }) {
  if (!error) return null;
  return <p role="alert" className="intake-alert">{error}</p>;
}

function Summary({ draft, mode }: { draft: IntakeDraft; mode: ModeLabel }) {
  return (
    <dl className="intake-summary">
      <dt>Project</dt>
      <dd>{codeText(draft)}</dd>
      <dt>Limits</dt>
      <dd>{limitsText(draft)}</dd>
      <dt>Mode</dt>
      <dd>{MODE_SHORT[mode]}</dd>
    </dl>
  );
}

interface IdentifyProps extends EntryProps {
  onDraft: (patch: Partial<IntakeDraft>) => void;
  canContinue: boolean;
  chainageError: string | null;
  onContinue: () => void;
}

export function IdentifyScreen({
  mode,
  watermark,
  draft,
  onDraft,
  busy,
  error,
  canContinue,
  chainageError,
  onContinue,
}: IdentifyProps) {
  return (
    <IntakeStep label="New workspace — Identify" watermark={watermark}>
      <Summary draft={draft} mode={mode} />
      <div className="intake-field">
        <label htmlFor="intake-code">Project code</label>
        <input
          id="intake-code"
          type="text"
          placeholder="Enter a code"
          value={draft.code}
          onChange={(event) => onDraft({ code: event.target.value })}
        />
      </div>
      <div className="intake-field">
        <label htmlFor="intake-bid-date">Bid date</label>
        <input
          id="intake-bid-date"
          type="date"
          value={draft.bidDate}
          onChange={(event) => onDraft({ bidDate: event.target.value })}
        />
      </div>
      <div className="intake-field">
        <label htmlFor="intake-chainage">Design chainage</label>
        <input
          id="intake-chainage"
          type="text"
          aria-invalid={chainageError ? true : undefined}
          placeholder="0+000 to 5+000"
          value={draft.chainage}
          onChange={(event) => onDraft({ chainage: event.target.value })}
        />
      </div>
      <AlertLine error={error ?? chainageError} />
      <div className="intake-actions">
        <button type="button" className="btn btn--filled" onClick={onContinue} disabled={!canContinue || busy}>
          Continue
        </button>
        <Link className="btn btn--ghost" to="/">Back</Link>
      </div>
    </IntakeStep>
  );
}

interface AddPackageProps extends EntryProps {
  zipName: string | null;
  manifest: PackageManifest | null;
  uploadFraction: number | null;
  onChooseZip: (file: File | null) => void;
  onContinue: () => void;
  onBack: () => void;
}

export function AddPackageScreen({
  mode,
  watermark,
  draft,
  busy,
  error,
  zipName,
  manifest,
  uploadFraction,
  onChooseZip,
  onContinue,
  onBack,
}: AddPackageProps) {
  const uploadPercent = uploadFraction === null ? 0 : Math.round(uploadFraction * 100);
  return (
    <IntakeStep label="New workspace — Add package" watermark={watermark}>
      <Summary draft={draft} mode={mode} />
      <div className="intake-field">
        <label htmlFor="intake-zip">Choose the DPR package</label>
        <p className="muted">Choose a zip of the DPR package. It is uploaded to this workspace.</p>
        <input
          id="intake-zip"
          type="file"
          accept=".zip,application/zip"
          disabled={busy}
          onChange={(event) => onChooseZip(event.target.files?.[0] ?? null)}
        />
      </div>
      <dl className="intake-summary">
        <dt>Zip</dt>
        <dd>{zipName ?? NOT_REPORTED}</dd>
        <dt>Package</dt>
        <dd>{manifest ? manifestSummary(manifest) : NOT_REPORTED}</dd>
      </dl>
      {uploadFraction !== null && (
        <div role="progressbar" aria-label="Upload progress" aria-valuemin={0} aria-valuemax={100} aria-valuenow={uploadPercent} className="intake-progress">
          <div style={{ width: `${uploadPercent}%` }} />
        </div>
      )}
      <AlertLine error={error} />
      <div className="intake-actions">
        <button type="button" className="btn btn--filled" onClick={onContinue} disabled={busy || zipName === null}>
          {busy ? 'Uploading…' : 'Continue'}
        </button>
        <button type="button" className="btn btn--ghost" onClick={onBack} disabled={busy}>
          Back
        </button>
      </div>
    </IntakeStep>
  );
}

interface ReviewProps extends EntryProps {
  zipName: string | null;
  manifest: PackageManifest | null;
  typeNotice: string | null;
  onDraft: (patch: Partial<IntakeDraft>) => void;
  onSetType: (file: PackageFile, type: DocType) => void;
  onStart: () => void;
  onBack: () => void;
}

export function ReviewScreen({
  mode,
  watermark,
  draft,
  onDraft,
  busy,
  error,
  zipName,
  manifest,
  typeNotice,
  onSetType,
  onStart,
  onBack,
}: ReviewProps) {
  return (
    <IntakeStep label="New workspace — Review" watermark={watermark}>
      <dl className="intake-summary">
        <dt>Project</dt>
        <dd>{codeText(draft)}</dd>
        <dt>Zip</dt>
        <dd>{zipName ?? NOT_REPORTED}</dd>
        <dt>Package</dt>
        <dd>{manifest ? manifestSummary(manifest) : NOT_REPORTED}</dd>
        <dt>Design chainage</dt>
        <dd>{limitsText(draft)}</dd>
        <dt>Processing</dt>
        <dd>Local processing on this computer</dd>
        <dt>Mode</dt>
        <dd>{MODE_SHORT[mode]}</dd>
      </dl>
      <label className="intake-check">
        <input
          type="checkbox"
          checked={draft.confirmed}
          onChange={(event) => onDraft({ confirmed: event.target.checked })}
        />
        <span>I understand observations are for officer review.</span>
      </label>
      <AlertLine error={error} />
      <div className="intake-actions">
        <button type="button" className="btn btn--filled" onClick={onStart} disabled={busy || !draft.confirmed || manifest === null}>
          Start reading
        </button>
        <button type="button" className="btn btn--ghost" onClick={onBack} disabled={busy}>
          Back
        </button>
      </div>
      <PackageList manifest={manifest} busy={busy} notice={typeNotice} onSetType={onSetType} />
    </IntakeStep>
  );
}
