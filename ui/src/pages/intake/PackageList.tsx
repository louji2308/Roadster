import type { CSSProperties } from 'react';
import type { PackageFile, PackageManifest } from '../../api/types';
import {
  DOC_TYPE_OPTIONS,
  NOT_REPORTED,
  bytesText,
  isTypeUnconfirmed,
  manifestSummary,
  typeLabel,
  type DocType,
} from './intakeModel';

const STATUS_TEXT: Record<PackageFile['status'], string> = {
  READABLE: 'Readable',
  UNSUPPORTED_FORMAT: 'Unsupported format',
  NOT_A_DOCUMENT: 'Not a document',
  PACKAGE_MANIFEST: 'Package manifest',
};

const FONT = '400 14px/1.4 Inter, sans-serif';

const HEAD: CSSProperties = {
  padding: '8px 10px',
  borderBottom: '1px solid #202722',
  textAlign: 'left',
  fontWeight: 600,
};

const CELL: CSSProperties = {
  padding: '8px 10px',
  borderBottom: '1px solid #d9dfda',
  verticalAlign: 'top',
  textAlign: 'left',
};

interface PackageListProps {
  manifest: PackageManifest | null;
  busy: boolean;
  notice: string | null;
  onSetType: (file: PackageFile, type: DocType) => void;
}

export function PackageList({ manifest, busy, notice, onSetType }: PackageListProps) {
  if (manifest === null) {
    return (
      <section aria-label="Package files" style={{ font: FONT, padding: '24px 0' }}>
        <h3 style={{ margin: 0 }}>Package files</h3>
        <p>{NOT_REPORTED}. The files are listed when the zip is uploaded to this workspace.</p>
      </section>
    );
  }
  const unconfirmed = manifest.files.filter(isTypeUnconfirmed).length;
  return (
    <section aria-label="Package files" style={{ font: FONT, padding: '24px 0' }}>
      <h3 style={{ margin: '0 0 8px' }}>Package files</h3>
      <p style={{ margin: '0 0 8px' }}>{manifestSummary(manifest)}</p>
      {unconfirmed > 0 && (
        <p role="status" style={{ margin: '0 0 8px' }}>
          {unconfirmed} {unconfirmed === 1 ? 'file has' : 'files have'} type not confirmed. Coverage reports the
          findings each one blocks after a run.
        </p>
      )}
      {notice && (
        <p role="status" style={{ margin: '0 0 8px' }}>
          {notice}
        </p>
      )}
      <table style={{ width: '100%', borderCollapse: 'collapse', font: FONT }}>
        <thead>
          <tr>
            <th style={HEAD}>File</th>
            <th style={HEAD}>Type</th>
            <th style={HEAD}>SHA-256</th>
            <th style={HEAD}>Pages</th>
          </tr>
        </thead>
        <tbody>
          {manifest.files.map((file) => (
            <tr key={file.path}>
              <td style={CELL}>
                <strong>{file.path}</strong>
                <br />
                {bytesText(file.size)} / {file.reason ? `${STATUS_TEXT[file.status]}: ${file.reason}` : STATUS_TEXT[file.status]}
              </td>
              <td style={CELL}>
                <TypeCell file={file} busy={busy} onSetType={onSetType} />
              </td>
              <td style={CELL}>
                <code style={{ overflowWrap: 'anywhere' }}>{file.sha256 || NOT_REPORTED}</code>
              </td>
              <td style={CELL}>{file.page_count ?? NOT_REPORTED}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}

function TypeCell({
  file,
  busy,
  onSetType,
}: {
  file: PackageFile;
  busy: boolean;
  onSetType: (file: PackageFile, type: DocType) => void;
}) {
  if (file.status !== 'READABLE') return <span>{NOT_REPORTED}</span>;
  if (!isTypeUnconfirmed(file)) {
    return (
      <span>
        {typeLabel(file.document_type)}
        {file.type_reason && !file.type_confirmed ? (
          <small title={file.type_reason}> (read from the title page; confirm it)</small>
        ) : null}
      </span>
    );
  }
  return (
    <>
      <span>type not confirmed</span>
      {file.type_reason ? <small> ({file.type_reason})</small> : null}
      <br />
      <select
        aria-label={`Type for ${file.path}`}
        value=""
        disabled={busy}
        onChange={(event) => {
          const value = event.target.value;
          if (value !== '') onSetType(file, value as DocType);
        }}
      >
        <option value="">Choose type</option>
        {DOC_TYPE_OPTIONS.map((option) => (
          <option key={option.value} value={option.value}>
            {option.label}
          </option>
        ))}
      </select>
    </>
  );
}
