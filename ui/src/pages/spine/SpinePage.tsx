import { Card, StampBand, Watermark } from '../../components/kit';

export interface SpineMarker {
  id: string;
  chainageM: number;
  label: string;
  severity: 'CRITICAL' | 'MAJOR' | 'MINOR' | 'ADVISORY';
}

export const SYNTHETIC_SPINE: { startM: number; endM: number; markers: SpineMarker[] } = {
  startM: 0,
  endM: 12000,
  markers: [
    { id: 'SYN-M-01', chainageM: 1250, label: 'Bridge schedule', severity: 'MAJOR' },
    { id: 'SYN-M-02', chainageM: 4800, label: 'Culvert quantity', severity: 'CRITICAL' },
    { id: 'SYN-M-03', chainageM: 7300, label: 'Span wording', severity: 'MINOR' },
    { id: 'SYN-M-04', chainageM: 10900, label: 'Pavement item', severity: 'ADVISORY' },
  ],
};

const WIDTH = 1000;
const LEFT = 40;
const RIGHT = 960;
const AXIS_Y = 80;

export function chainageToX(chainageM: number, startM: number, endM: number): number {
  const span = endM - startM;
  if (span <= 0) return LEFT;
  const ratio = (chainageM - startM) / span;
  return LEFT + Math.min(1, Math.max(0, ratio)) * (RIGHT - LEFT);
}

export function formatChainage(metres: number): string {
  const km = Math.floor(metres / 1000);
  const rest = Math.round(metres % 1000);
  return `${km}+${String(rest).padStart(3, '0')}`;
}

export function SpinePage() {
  const { startM, endM, markers } = SYNTHETIC_SPINE;
  return (
    <main className="spine-page">
      <StampBand />
      <h1 className="display-title">Chainage spine</h1>
      <p>Each marker sits at its chainage on the spine. Positions are approximate at DPR stage.</p>
      <Card eyebrow="SYNTHETIC" title="Spine" tone="sky" footnote="MACHINE-GENERATED — FOR OFFICER REVIEW">
        <Watermark mode="SYNTHETIC" />
        <svg viewBox={`0 0 ${WIDTH} 140`} width="100%" role="img" aria-label="Chainage spine with findings">
          <line x1={LEFT} y1={AXIS_Y} x2={RIGHT} y2={AXIS_Y} stroke="#000" strokeWidth="4" />
          <text x={LEFT} y={AXIS_Y + 30} fontSize="14">{formatChainage(startM)}</text>
          <text x={RIGHT} y={AXIS_Y + 30} fontSize="14" textAnchor="end">{formatChainage(endM)}</text>
          {markers.map((marker, index) => {
            const x = chainageToX(marker.chainageM, startM, endM);
            const above = index % 2 === 0;
            return (
              <g key={marker.id} data-marker={marker.id} data-severity={marker.severity}>
                <line x1={x} y1={AXIS_Y} x2={x} y2={above ? AXIS_Y - 28 : AXIS_Y + 12} stroke="#000" strokeWidth="2" />
                <circle cx={x} cy={AXIS_Y} r="8" fill="#ffffff" stroke="#000" strokeWidth="2" />
                <text x={x} y={above ? AXIS_Y - 34 : AXIS_Y + 48} fontSize="13" textAnchor="middle">
                  {marker.label} · {formatChainage(marker.chainageM)}
                </text>
              </g>
            );
          })}
        </svg>
      </Card>
    </main>
  );
}
