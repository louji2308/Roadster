import { Link, useSearchParams } from 'react-router-dom';
import { getChainageSpine } from '../../api/client';
import { NOT_RUN_COPY } from '../../api/workspace';
import type { Asset, ChainageSpineResponse, Claim } from '../../api/types';
import { StampBand, StatePanel, Watermark } from '../../components/kit';
import { useProjectResource } from '../coverage/useProjectResource';
import { LINK_STYLE, LiveText, MACHINE_GENERATED_COPY, TemplateCanvas } from '../coverage/TemplateCanvas';
import { SPINE_SHAPES } from './spine-shapes';

const CANVAS_HEIGHT = 1090;
const AXIS_LEFT = 309;
const AXIS_WIDTH = 975;
const AXIS_TOP = 450;
const AXIS_HEIGHT = 320;
const ROW_TOP = 476;
const ROW_PITCH = 41;
const MAX_TICKS = 6;

type Basis = 'DESIGN' | 'EXISTING';

export function SpinePage() {
  const [resource, retry] = useProjectResource(getChainageSpine);
  return (
    <div className="spine-page">
      <StampBand text={MACHINE_GENERATED_COPY} />
      {resource.state === 'loading' && (
        <StatePanel kind="loading" title="Loading chainage spine" text="Reading the chainage spine from the server." />
      )}
      {resource.state === 'error' && (
        <StatePanel kind="error" title="Chainage spine could not load" text={resource.message} actionLabel="Retry" onAction={retry} />
      )}
      {resource.state === 'not-run' && <StatePanel kind="empty" title="Not run" text={NOT_RUN_COPY} />}
      {resource.state === 'empty' && (
        <StatePanel kind="empty" title="No chainage spine yet" text="Import a package to place claims along the chainage." />
      )}
      {resource.state === 'ready' && resource.data.assets.length === 0 && resource.data.claims.length === 0 && (
        <StatePanel kind="empty" title="No chainage spine yet" text="Run a validation to place claims along the chainage." />
      )}
      {resource.state === 'ready' && (resource.data.assets.length > 0 || resource.data.claims.length > 0) && (
        <SpineView data={resource.data} />
      )}
    </div>
  );
}

function SpineView({ data }: { data: ChainageSpineResponse }) {
  const [params] = useSearchParams();
  const basis: Basis = params.get('basis') === 'existing' ? 'EXISTING' : 'DESIGN';
  const modeLabel = data.mode === 'SYNTHETIC' ? 'SYNTHETIC' : 'REAL';
  const { assets, claims } = data;

  const docs = unique(claims.map((claim) => claim.anchor.doc_id));
  const chainages = [
    ...assets.map((asset) => toNumber(asset.chainage_m)),
    ...claims.map((claim) => toNumber(claim.chainage_m)),
  ].filter((value): value is number => value !== null);
  const low = chainages.length ? Math.min(...chainages) : 0;
  const high = chainages.length ? Math.max(...chainages) : 0;
  const start = Math.floor(low / 1000) * 1000;
  const end = Math.max(start + 1000, Math.ceil(high / 1000) * 1000);
  const step = 1000 * Math.max(1, Math.ceil((end - start) / 1000 / MAX_TICKS));
  const ticks: number[] = [];
  for (let tick = start; tick <= end; tick += step) ticks.push(tick);
  const xOf = (chainage: number) => AXIS_LEFT + ((chainage - start) / (end - start)) * AXIS_WIDTH;

  const flagged = flaggedKeys(claims);
  const shown = claims.filter((claim) => claim.basis === basis && toNumber(claim.chainage_m) !== null);
  const selected = assets.find((asset) => asset.basis === basis && toNumber(asset.chainage_m) !== null)
    ?? assets.find((asset) => toNumber(asset.chainage_m) !== null);
  const shift = selected ? basisShift(selected, assets) : null;
  const selectedChainage = selected ? toNumber(selected.chainage_m) : null;
  const basisName = basis === 'DESIGN' ? 'Design' : 'Existing';
  const title = selectedChainage === null
    ? `No ${basisName.toLowerCase()} position`
    : `${basisName} position ${formatChainage(selectedChainage)}`;
  const lede = shift === null || !selected
    ? 'Reported on one basis only.'
    : `Same ${selected.asset_type} · ${shift} m basis shift.`;

  const markers = shown.map((claim) => {
    const rowIndex = docs.indexOf(claim.anchor.doc_id);
    return {
      claim,
      cx: xOf(toNumber(claim.chainage_m) ?? start),
      cy: 487.5 + ROW_PITCH * rowIndex,
      conflict: flagged.has(claimKey(claim)),
    };
  });

  const overlay = (
    <>
      {ticks.map((tick) => (
        <rect key={`grid-${tick}`} x={xOf(tick)} y={AXIS_TOP} width={1} height={AXIS_HEIGHT} fill="#bdccc6" />
      ))}
      {docs.map((doc, index) => (
        <rect key={`rule-${doc}`} x={299} y={488 + ROW_PITCH * index} width={993} height={2} fill="#bdccc6" />
      ))}
      {markers.map(({ claim, cx, cy, conflict }) =>
        conflict ? (
          <g key={claim.id} data-marker={claim.id} data-flagged="true">
            <circle cx={cx} cy={cy} r={9} fill="#ae351d" />
            <circle cx={cx} cy={cy} r={7.5} fill="#ffe1d5" />
          </g>
        ) : (
          <circle key={claim.id} data-marker={claim.id} cx={cx} cy={cy} r={9} fill="#202722" />
        ),
      )}
      <rect x={63} y={313} width={126} height={44} rx={22} fill="#202722" />
      <rect x={64} y={314} width={124} height={42} rx={21} fill={basis === 'DESIGN' ? '#e9dcff' : '#ffffff'} />
      <rect x={217} y={313} width={134} height={44} rx={22} fill="#202722" />
      <rect x={218} y={314} width={132} height={42} rx={21} fill={basis === 'EXISTING' ? '#e9dcff' : '#ffffff'} />
      <circle cx={92} cy={798} r={7} fill="#202722" />
      <circle cx={313} cy={798} r={7} fill="#ae351d" />
    </>
  );

  return (
    <>
      <Watermark mode={data.mode} />
      <TemplateCanvas height={CANVAS_HEIGHT} shapes={SPINE_SHAPES} overlay={overlay}>
        <LiveText x={64} y={156} w={300} h={16} family="mono" size={13} weight={500} color="#50605a">
          {`CHAINAGE   /   ${formatChainage(start)} TO ${formatChainage(end)}`}
        </LiveText>
        <LiveText x={62} y={181} w={470} h={67} family="lilita" size={54} weight={400} color="#202722">
          The chainage spine
        </LiveText>
        <LiveText x={65} y={257} w={816} h={25} family="grotesk" size={20} weight={400} color="#50605a">
          Read vertically to compare what each source says about the same point along the corridor.
        </LiveText>

        <LiveText x={81} y={325} w={92} h={20} family="grotesk" size={16} weight={700} color="#202722">
          <Link to="/spine?basis=design" style={LINK_STYLE}>Design basis</Link>
        </LiveText>
        <LiveText x={235} y={325} w={101} h={20} family="grotesk" size={16} weight={700} color="#202722">
          <Link to="/spine?basis=existing" style={LINK_STYLE}>Existing basis</Link>
        </LiveText>

        <LiveText x={88} y={405} w={50} h={16} family="mono" size={13} weight={500} color="#50605a">
          SOURCE
        </LiveText>
        <LiveText x={309} y={405} w={143} h={16} family="mono" size={13} weight={500} color="#50605a">
          CHAINAGE IN METRES
        </LiveText>
        {ticks.map((tick) => (
          <LiveText key={`label-${tick}`} x={xOf(tick) - 19} y={426} w={45} h={17} family="mono" size={14} weight={500} color="#202722">
            {formatChainage(tick)}
          </LiveText>
        ))}
        {docs.map((doc, index) => (
          <LiveText key={doc} x={88} y={ROW_TOP + ROW_PITCH * index} w={220} h={21} family="grotesk" size={17} weight={400} color="#202722">
            {doc}
          </LiveText>
        ))}
        {placeFlagLabels(markers.filter((marker) => marker.conflict)).map(({ claim, x, y, text }) => (
          <LiveText key={`flag-${claim.id}`} x={x} y={y} w={120} h={16} family="mono" size={13} weight={500} color="#ae351d">
            {text}
          </LiveText>
        ))}

        <LiveText x={106} y={790} w={130} h={16} family="mono" size={13} weight={500} color="#50605a">
          STRUCTURE
        </LiveText>
        <LiveText x={328} y={790} w={200} h={16} family="mono" size={13} weight={500} color="#50605a">
          LABELLED DISAGREEMENT
        </LiveText>

        <LiveText x={87} y={873} w={237} h={16} family="mono" size={13} weight={500} color="#50605a">
          {`${selected?.id ?? 'NO STRUCTURE'}   /   SELECTED STRUCTURE`}
        </LiveText>
        <LiveText x={87} y={904} w={400} h={31} family="happy" size={25} weight={400} color="#202722">
          {title}
        </LiveText>
        <LiveText x={490} y={902} w={674} h={22} family="grotesk" size={18} weight={400} color="#50605a">
          {lede}
        </LiveText>
        {selected && (
          <LiveText x={1121} y={779} w={134} h={20} family="grotesk" size={16} weight={700} color="#202722">
            <Link to="/workbench" style={LINK_STYLE}>{`Inspect ${selected.id}`}</Link>
          </LiveText>
        )}

        <LiveText x={64} y={1044} w={676} h={17} family="grotesk" size={14} weight={400} color="#50605a">
          Prototype built for the NHAI Innovation Hackathon. Confers no right or preference in any NHAI procurement.
        </LiveText>
        <LiveText x={933} y={1035} w={299} h={16} family="mono" size={13} weight={500} color="#202722">
          {`ROADSTER   /   CHAINAGE   /   ${modeLabel}`}
        </LiveText>
        <LiveText x={933} y={1058} w={312} h={16} family="grotesk" size={13} weight={500} color="#50605a">
          Drawn by Roadster   ·   Checked by officer  __________
        </LiveText>
      </TemplateCanvas>
    </>
  );
}

function formatChainage(metres: number): string {
  const km = Math.floor(metres / 1000);
  const rest = Math.round(metres - km * 1000);
  return `${km}+${String(rest).padStart(3, '0')}`;
}

/** Shows the value once: the unit is appended only when the API literal does not already carry it. */
function flagText(claim: Claim): string {
  const unit = claim.unit ?? '';
  if (claim.empty_state || !unit || claim.literal.includes(unit)) return claim.literal;
  return `${claim.literal} ${unit}`;
}

/** Places each flagged label beside its marker; a label that would land on another one stacks above it. */
function placeFlagLabels(
  items: { claim: Claim; cx: number; cy: number }[],
): { claim: Claim; x: number; y: number; text: string }[] {
  const placed: { x: number; y: number; cy: number }[] = [];
  return [...items]
    .sort((a, b) => a.cy - b.cy || a.cx - b.cx)
    .map(({ claim, cx, cy }) => {
      const x = cx + 15;
      let y = cy - 16;
      while (placed.some((other) => other.cy === cy && other.y === y && Math.abs(other.x - x) < 120)) y -= 16;
      placed.push({ x, y, cy });
      return { claim, x, y, text: flagText(claim) };
    });
}

function claimKey(claim: Claim): string {
  return `${claim.entity_type}|${claim.entity_key}|${claim.attribute}`;
}

function flaggedKeys(claims: Claim[]): Set<string> {
  const literals = new Map<string, Set<string>>();
  for (const claim of claims) {
    const key = claimKey(claim);
    literals.set(key, (literals.get(key) ?? new Set<string>()).add(claim.literal));
  }
  return new Set([...literals].filter(([, values]) => values.size > 1).map(([key]) => key));
}

function basisShift(asset: Asset, assets: Asset[]): string | null {
  const design = toNumber(assets.find((other) => other.id === asset.id && other.basis === 'DESIGN')?.chainage_m);
  const existing = toNumber(assets.find((other) => other.id === asset.id && other.basis === 'EXISTING')?.chainage_m);
  if (design === null || existing === null) return null;
  return String(Math.round(Math.abs(design - existing) * 100) / 100);
}

function toNumber(value: string | number | null | undefined): number | null {
  if (value === null || value === undefined || value === '') return null;
  const parsed = Number(value);
  return Number.isFinite(parsed) ? parsed : null;
}

function unique(values: string[]): string[] {
  return [...new Set(values)];
}
