import type { CSSProperties } from 'react';
import { Link } from 'react-router-dom';
import { TemplateScreen } from '../landing/template/TemplateScreen';
import { chromeOverrides, MODE_SHORT, type ModeLabel } from '../landing/template/chrome';
import type { TextOverrides } from '../landing/template/types';
import { addPackage } from '../landing/template/screens/new-workspace-add-package';
import { identify } from '../landing/template/screens/new-workspace-identify';
import { review } from '../landing/template/screens/new-workspace-review';
import { STAGES, packageDescription, type IntakeDraft } from './intakeModel';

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
  onContinue,
  onBack,
  onZipFile,
}: AddPackageProps) {
  const synthetic = draft.source === 'synthetic';
  const missingPackage = !synthetic && draft.zipName === '' && draft.localPath.trim() === '';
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
    t26: packageDescription(draft) || 'No package chosen',
    t27: draft.source === 'zip' ? 'Uploaded and checked when reading starts.' : 'Listed after the import job runs.',
    t29: (
      <button type="button" onClick={onContinue} disabled={busy || missingPackage}>
        Continue   →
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
          onChange={(event) => onDraft({ source: event.target.checked ? 'synthetic' : 'local' })}
        />
      </label>
      {!synthetic && (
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
          onChange={(event) => onDraft({ localPath: event.target.value, source: 'local' })}
          style={{ left: 113, top: 534, width: 392, height: 26, fontWeight: 400 }}
        />
      )}
      <AlertLine
        error={error ?? (missingPackage ? 'Choose a zip package, or enter a local folder path, or use the synthetic package.' : null)}
        top={760}
      />
    </TemplateScreen>
  );
}

interface ReviewProps extends EntryProps {
  onStart: () => void;
  onBack: () => void;
}

export function ReviewScreen({ mode, watermark, draft, onDraft, busy, error, onStart, onBack }: ReviewProps) {
  const text: TextOverrides = {
    ...chromeOverrides(review, mode, codeOf(draft) || 'No project yet'),
    t19: codeOf(draft) || '—',
    t20: packageDescription(draft) || 'No folder entered',
    t21: draft.chainage.trim() ? `Design · ${draft.chainage.trim()}` : 'Design · not set',
    t22: `${STAGES.length} stages · Local processing`,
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
