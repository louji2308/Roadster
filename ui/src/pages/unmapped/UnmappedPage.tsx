import { useState } from 'react';
import { Button, Card, StampBand, StatePanel } from '../../components/kit';

export interface UnmappedHeader {
  id: string;
  source: string;
  header: string;
  occurrences: number;
}

export const CANONICAL_FIELDS = ['chainage_from', 'chainage_to', 'quantity', 'unit_rate', 'item_description'] as const;

export const SYNTHETIC_UNMAPPED: UnmappedHeader[] = [
  { id: 'UNM-01', source: 'SYN-SCHEDULE-B', header: 'Qty (nos.)', occurrences: 3 },
  { id: 'UNM-02', source: 'SYN-WORKBOOK', header: 'Ch. from', occurrences: 2 },
];

export function UnmappedPage() {
  const [choices, setChoices] = useState<Record<string, string>>({});
  const [staged, setStaged] = useState<string[]>([]);

  const stage = (header: UnmappedHeader) => {
    const field = choices[header.id];
    if (!field) return;
    setStaged((prev) => [...prev, `${header.header} → ${field}`]);
  };

  return (
    <main className="unmapped-page">
      <StampBand />
      <h1 className="display-title">Unmapped headers</h1>
      <p>Headers the normaliser could not map. Choose a field to stage a local override for the next run.</p>
      {SYNTHETIC_UNMAPPED.length === 0 ? (
        <StatePanel kind="empty" title="All headers mapped" text="Nothing needs an override." />
      ) : (
        <Card eyebrow="SYNTHETIC" title="Headers to map" tone="gray" footnote="Overrides stay on this machine.">
          <table className="unmapped-table">
            <thead>
              <tr>
                <th>Source</th>
                <th>Header</th>
                <th>Seen</th>
                <th>Map to</th>
                <th />
              </tr>
            </thead>
            <tbody>
              {SYNTHETIC_UNMAPPED.map((header) => (
                <tr key={header.id} data-header={header.id}>
                  <td>{header.source}</td>
                  <td>{header.header}</td>
                  <td className="tnum">{header.occurrences}</td>
                  <td>
                    <select
                      aria-label={`Map ${header.header}`}
                      value={choices[header.id] ?? ''}
                      onChange={(event) => setChoices((prev) => ({ ...prev, [header.id]: event.target.value }))}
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
                    <Button size="sm" variant="ghost" onClick={() => stage(header)} disabled={!choices[header.id]}>
                      Stage override
                    </Button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </Card>
      )}
      {staged.length > 0 && (
        <ul className="staged-list" data-testid="staged-overrides">
          {staged.map((line) => (
            <li key={line}>{line}</li>
          ))}
        </ul>
      )}
    </main>
  );
}
