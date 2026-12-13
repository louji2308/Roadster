import { useState } from 'react';
import { getUnmappedHeaders } from '../../api/client';
import { NOT_RUN_COPY } from '../../api/workspace';
import type { UnmappedHeader } from '../../api/types';
import { Button, Card, StampBand, StatePanel } from '../../components/kit';
import { useProjectResource } from '../coverage/useProjectResource';
import './unmapped.css';

export const CANONICAL_FIELDS = ['chainage_from', 'chainage_to', 'quantity', 'unit_rate', 'item_description'] as const;

const rowKey = (header: UnmappedHeader) => `${header.doc_id}\u0000${header.observed_header}`;

export function UnmappedPage() {
  const [shown, setShown] = useState(25);
  const [resource, retry] = useProjectResource(getUnmappedHeaders);
  const [choices, setChoices] = useState<Record<string, string>>({});
  const [staged, setStaged] = useState<string[]>([]);

  if (resource.state === 'loading') {
    return (
      <section className="page unmapped-page">
        <StatePanel kind="loading" title="Loading headers" text="Reading unmapped headers from the API." />
      </section>
    );
  }
  if (resource.state === 'error') {
    return (
      <section className="page unmapped-page">
        <StatePanel kind="error" title="Headers unavailable" text={resource.message} actionLabel="Try again" onAction={retry} />
      </section>
    );
  }
  if (resource.state === 'not-run') {
    return (
      <section className="page unmapped-page">
        <StatePanel kind="empty" title="Not run" text={NOT_RUN_COPY} />
      </section>
    );
  }
  if (resource.state === 'empty') {
    return (
      <section className="page unmapped-page">
        <StatePanel kind="empty" title="No project loaded" text="Import a project from Intake, then run the check." />
      </section>
    );
  }

  const { items, mode } = resource.data;

  const stage = (header: UnmappedHeader) => {
    const field = choices[rowKey(header)];
    if (!field) return;
    setStaged((prev) => [...prev, `${header.observed_header} \u2192 ${field}`]);
  };

  return (
    <section className="page unmapped-page">
      <StampBand />
      <h1>Unmapped headers</h1>
      <p className="unmapped-page__intro">
        Headers the normaliser could not map. Choose a field to stage a local override for the next run.
      </p>
      {items.length === 0 ? (
        <StatePanel kind="empty" title="All headers mapped" text="Nothing needs an override." />
      ) : (
        <Card eyebrow={mode} title="Headers to map" tone="gray" footnote="Overrides stay on this machine.">
          <table className="unmapped-table">
            <thead>
              <tr>
                <th scope="col">Source</th>
                <th scope="col">Header</th>
                <th scope="col">Seen</th>
                <th scope="col">Map to</th>
                <th scope="col" aria-label="Action" />
              </tr>
            </thead>
            <tbody>
              {items.slice(0, shown).map((header) => {
                const key = rowKey(header);
                return (
                  <tr key={key}>
                    <td>{header.doc_id}</td>
                    <td>{header.observed_header}</td>
                    <td className="tnum">{header.occurrences}</td>
                    <td>
                      <select
                        aria-label={`Map ${header.observed_header}`}
                        value={choices[key] ?? ''}
                        onChange={(event) => setChoices((prev) => ({ ...prev, [key]: event.target.value }))}
                      >
                        <option value="">Choose a field</option>
                        {CANONICAL_FIELDS.map((field) => (
                          <option key={field} value={field}>
                            {field}
                          </option>
                        ))}
                      </select>
                    </td>
                    <td>
                      <Button size="sm" variant="ghost" onClick={() => stage(header)} disabled={!choices[key]}>
                        Stage override
                      </Button>
                    </td>
                  </tr>
                );
              })}
            </tbody>
          </table>
          {items.length > shown && (
            <Button size="sm" variant="ghost" onClick={() => setShown((n) => n + 25)}>
              Show {Math.min(25, items.length - shown)} more ({items.length - shown} left)
            </Button>
          )}
        </Card>
      )}
      {staged.length > 0 && (
        <ul className="staged-list" data-testid="staged-overrides">
          {staged.map((line, index) => (
            <li key={`${index}-${line}`}>{line}</li>
          ))}
        </ul>
      )}
    </section>
  );
}
