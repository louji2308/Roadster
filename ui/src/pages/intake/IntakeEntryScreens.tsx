import type { CSSProperties } from 'react';
import { Link } from 'react-router-dom';
import type { PackageManifest } from '../../api/types';
import { TemplateScreen } from '../landing/template/TemplateScreen';
import { chromeOverrides, MODE_SHORT, type ModeLabel } from '../landing/template/chrome';
import type { TextOverrides } from '../landing/template/types';
import { addPackage } from '../landing/template/screens/new-workspace-add-package';
import { identify } from '../landing/template/screens/new-workspace-identify';
import { review } from '../landing/template/screens/new-workspace-review';
import { STAGES, manifestSummary, packageDescription, type IntakeDraft } from './intakeModel';

interface EntryProps {
  mode: ModeLabel;
  watermark?: 'SYNTHETIC';
  draft: IntakeDraft;
  onDraft: (patch: Partial<IntakeDraft>) => void;
  busy: boolean;
  error: string | null;
}

/** Covers template artwork boxes that have no field behind them. White matches the card they sit in. */
const UNLABELLED_BOX: CSSProperties = { position: 'absolute', background: '#ffffff' };

function codeOf(draft: IntakeDraft): string {
  return draft.code.trim();
}

function titleOf(draft: IntakeDraft): string {
  return codeOf(draft) || 'Untitled project';
}

function modeRow(mode: ModeLabel): string {
  return `Mode         ${MODE_SHORT[mode]}`;
}

function limitsRow(draft: IntakeDraft): string {
  return `Limits       ${draft.chainage.trim() || '—'}`;
}

function AlertLine({ error, top }: { error: string | null; top: number }) {
  if (!error) return null;
  return (
    <p role="alert" className="tpl-alert" style={{ left: 90, top }}>
      {error}
    </p>
  );
}

interface IdentifyProps extends EntryProps {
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
  const text: TextOverrides = {
    ...chromeOverrides(identify, mode, codeOf(draft) || 'No project yet'),
    t14: null,
    t15: null,
    t16: null,
    t19: null,
    t20: null,
    t23: titleOf(draft),
    t24: `Project      ${codeOf(draft) || '—'}`,
    t25: null,
    t26: null,
    t27: limitsRow(draft),
    t28: modeRow(mode),
    t30: null,
    t31: null,
    t32: (
      <button type="button" onClick={onContinue} disabled={!canContinue || busy}>
        Continue   →
      </button>
    ),
    t33: <Link to="/">Back</Link>,
    t34: `${codeOf(draft) || 'NEW PROJECT'}    /    SHEET 04`,
  };
  return (
    <TemplateScreen id="intake-identify" label="New workspace · Identify" spec={identify} text={text} mode={watermark}>
      <div aria-hidden="true" style={{ ...UNLABELLED_BOX, left: 362, top: 431, width: 236, height: 50 }} />
      <div aria-hidden="true" style={{ ...UNLABELLED_BOX, left: 89, top: 533, width: 509, height: 50 }} />
      <input
        className="tpl-field"
        aria-label="Project code"
        placeholder="Enter a code"
        value={draft.code}
        onChange={(event) => onDraft({ code: event.target.value })}
        style={{ left: 103, top: 440, width: 260, height: 30 }}
      />
      <input
        className="tpl-field"
        type="date"
        aria-label="Bid date"
        value={draft.bidDate}
        onChange={(event) => onDraft({ bidDate: event.target.value })}
        style={{ left: 103, top: 638, width: 200, height: 30 }}
      />
      <input
        className="tpl-field"
        aria-label="Design chainage"
        aria-invalid={chainageError ? true : undefined}
        placeholder="0+000 – 5+000"
        value={draft.chainage}
        onChange={(event) => onDraft({ chainage: event.target.value })}
        style={{ left: 376, top: 638, width: 260, height: 30 }}
      />
      <AlertLine error={error ?? chainageError} top={760} />
    </TemplateScreen>
  );
}

interface AddPackageProps extends EntryProps {
  zipName: string | null;
  manifest: PackageManifest | null;
  uploadFraction: number | null;
  onChooseZip: (file: File | null) => void;
  onContinue: () => void;
  onBack: () => void;
  onZipFile: (file: File | null) => void;
}

export function AddPackageScreen({
  mode,
  watermark,
  draft,
  onDraft,
  busy,
  error,
  zipName,
  manifest,
  uploadFraction,
  onChooseZip,
  onContinue,
  onBack,
  onZipFile,
}: AddPackageProps) {
  const synthetic = draft.source === 'synthetic';
  const folder = draft.source === 'local';
  const missingZip = draft.source === 'zip' && zipName === null;
  const missingPath = folder && draft.localPath.trim() === '';
  const text: TextOverrides = {
    ...chromeOverrides(addPackage, mode, codeOf(draft) || 'No project yet'),
    t13: 'Choose the DPR package',
    t14: 'Choose a zip of the DPR package, or enter a local folder path.',
    t16: titleOf(draft),
    t17: `Project      ${codeOf(draft) || '—'}`,
    t18: null,
    t19: null,
    t20: limitsRow(draft),
    t21: modeRow(mode),
    t26: packageDescription(draft, zipName),
    t27: manifest ? manifestSummary(manifest) : folder ? 'Copied when the reading starts.' : 'Stored by the upload.',
    t29: (
      <button type="button" onClick={onContinue} disabled={busy || missingZip || missingPath}>
        {busy ? 'Uploading…' : 'Continue   →'}
      </button>
    ),
    t30: (
      <button type="button" onClick={onBack} disabled={busy}>
        Back
      </button>
    ),
    t31: `${codeOf(draft) || 'NEW PROJECT'}    /    SHEET 05`,
  };
  return (
    <TemplateScreen id="intake-package" label="New workspace · Add package" spec={addPackage} text={text} mode={watermark}>
      <label className="tpl-overlay" style={{ left: 88, top: 563 }}>
        <input
          type="checkbox"
          className="tpl-check"
          aria-label="Use synthetic package"
          checked={synthetic}
          disabled={busy}
          onChange={(event) => onDraft({ source: event.target.checked ? 'synthetic' : 'zip' })}
        />
      </label>
      {!synthetic && (
        <fieldset disabled={busy} style={{ position: 'absolute', left: 113, top: 462, border: 0, margin: 0, padding: 0, display: 'flex', gap: 24, font: '400 14px/1.2 Inter, sans-serif' }}>
          <label>
            <input
              type="radio"
              name="package-source"
              checked={draft.source === 'zip'}
              onChange={() => onDraft({ source: 'zip' })}
            />{' '}
            Upload a zip
          </label>
          <label>
            <input
              type="radio"
              name="package-source"
              checked={draft.source === 'local'}
              onChange={() => onDraft({ source: 'local' })}
            />{' '}
            Local folder path
          </label>
        </fieldset>
      )}
      {!synthetic && draft.source === 'zip' && (
        <input
          className="tpl-field"
          type="file"
          accept=".zip,application/zip"
          aria-label="Zip package"
          disabled={busy}
          onChange={(event) => onChooseZip(event.target.files?.[0] ?? null)}
          style={{ left: 113, top: 500, width: 392, height: 30, fontWeight: 400 }}
        />
      )}
      {folder && (
        <input
          type="file"
          className="tpl-field"
          accept=".zip,application/zip"
          aria-label="Zip package"
          onChange={(event) => {
            const file = event.target.files?.[0] ?? null;
            onZipFile(file);
            onDraft(
              file
                ? { source: 'zip', zipName: file.name }
                : { zipName: '', source: draft.localPath.trim() ? 'local' : 'zip' },
            );
          }}
          style={{ left: 113, top: 500, width: 392, height: 28, fontWeight: 400 }}
        />
      )}
      {!synthetic && (
        <input
          className="tpl-field"
          aria-label="Local folder path"
          placeholder="C:\\path\\to\\package"
          value={draft.localPath}
          disabled={busy}
          onChange={(event) => onDraft({ localPath: event.target.value, source: 'local' })}
          style={{ left: 113, top: 534, width: 392, height: 26, fontWeight: 400 }}
        />
      )}
      {uploadFraction !== null && (
        <div
          role="progressbar"
          aria-label="Upload progress"
          aria-valuemin={0}
          aria-valuemax={100}
          aria-valuenow={Math.round(uploadFraction * 100)}
          style={{ position: 'absolute', left: 113, top: 566, width: 392, height: 10, border: '1px solid #202722', background: '#ffffff', boxSizing: 'border-box' }}
        >
          <div style={{ width: `${Math.round(uploadFraction * 100)}%`, height: '100%', background: '#ffe078' }} />
        </div>
      )}
      <AlertLine
        error={
          error ??
          (missingZip ? 'Choose a zip file, or use the synthetic package.' : null) ??
          (missingPath ? 'Enter a local folder path, or use the synthetic package.' : null)
        }
        top={760}
      />
    </TemplateScreen>
  );
}

interface ReviewProps extends EntryProps {
  zipName: string | null;
  manifest: PackageManifest | null;
  onStart: () => void;
  onBack: () => void;
}

export function ReviewScreen({ mode, watermark, draft, onDraft, busy, error, zipName, manifest, onStart, onBack }: ReviewProps) {
  const text: TextOverrides = {
    ...chromeOverrides(review, mode, codeOf(draft) || 'No project yet'),
    t19: codeOf(draft) || '—',
    t20: packageDescription(draft, zipName),
    t21: draft.chainage.trim() ? `Design · ${draft.chainage.trim()}` : 'Design · not set',
    t22: manifest ? manifestSummary(manifest) : `${STAGES.length} steps reported by the run`,
    t24: titleOf(draft),
    t25: `Project      ${codeOf(draft) || '—'}`,
    t26: null,
    t27: null,
    t28: limitsRow(draft),
    t29: modeRow(mode),
    t31: null,
    t32: (
      <button type="button" onClick={onStart} disabled={busy || !draft.confirmed}>
        Start reading   →
      </button>
    ),
    t33: (
      <button type="button" onClick={onBack} disabled={busy}>
        Back
      </button>
    ),
    t34: `${codeOf(draft) || 'NEW PROJECT'}    /    SHEET 06`,
  };
  return (
    <TemplateScreen id="intake-review" label="New workspace · Review" spec={review} text={text} mode={watermark}>
      <label className="tpl-overlay" style={{ left: 90, top: 684 }}>
        <input
          type="checkbox"
          className="tpl-check"
          checked={draft.confirmed}
          onChange={(event) => onDraft({ confirmed: event.target.checked })}
        />{' '}
        <span>I understand observations are for officer review.</span>
      </label>
      <AlertLine error={error} top={760} />
    </TemplateScreen>
  );
}
