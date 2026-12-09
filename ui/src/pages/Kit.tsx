import {
  Button,
  ButtonLink,
  Card,
  EvidencePair,
  LadderDiagram,
  Marquee,
  PillNav,
  Ribbon,
  SeverityBadge,
  SkepticChips,
  StampBand,
  StatePanel,
  Sticker,
  VerdictBadge,
  Watermark,
} from '../components/kit';
import {
  SEVERITIES,
  STICKERS,
  STICKER_TONES,
  VERDICTS,
  type StickerTone,
} from '../design/tokens';
import type { EvidenceReading } from '../components/kit';
import { getMeta, listFindings, listProjects } from '../api/client';
import type { Anchor, ApiMeta, Finding } from '../api/types';
import { useLoad } from './workbench/route-b/useLoad';
import type { Loadable } from './landing/template/serverState';
import type { LoadState } from './workbench/route-b/useLoad';

const NAV_ITEMS = [
  { to: '/kit', label: 'Kit' },
  { to: '/kit#tokens', label: 'Tokens' },
  { to: '/kit#workbench', label: 'Workbench' },
];

const SWATCHES: { label: string; token: string; className: string }[] = [
  { label: 'Sky Wash', token: '--band-sky', className: 'swatch--sky' },
  { label: 'Concrete Gray', token: '--band-gray', className: 'swatch--gray' },
  { label: 'Electric Blue', token: '--sticker-blue', className: 'swatch--blue' },
  { label: 'Mint Pop', token: '--sticker-mint', className: 'swatch--mint' },
  { label: 'Lavender', token: '--sticker-lavender', className: 'swatch--lavender' },
  { label: 'Ember', token: '--sticker-ember', className: 'swatch--ember' },
  { label: 'Sunburst', token: '--sticker-sunburst', className: 'swatch--sunburst' },
  { label: 'Voltage Violet', token: '--sticker-violet', className: 'swatch--violet' },
  { label: 'Charcoal', token: '--charcoal', className: 'swatch--charcoal' },
];

function toneFor(index: number): StickerTone {
  return STICKER_TONES[index % STICKER_TONES.length];
}

interface KitFinding {
  meta: ApiMeta;
  finding: Finding | null;
}

async function loadFirstFinding(): Promise<KitFinding> {
  const [meta, projects] = await Promise.all([getMeta(), listProjects()]);
  const project = projects.items[0];
  if (!project) return { meta, finding: null };
  const findings = await listFindings(project.id);
  return { meta, finding: findings.items[0] ?? null };
}

function readingFor(anchor: Anchor | undefined, value: string | undefined, normalised: string | undefined): EvidenceReading {
  if (!anchor) return { document: '—', locator: '—', value: '—' };
  const location = 'page' in anchor.location ? `p. ${anchor.location.page}` : `sheet ${anchor.location.sheet}, cell ${anchor.location.cell}`;
  return { document: anchor.doc_id, locator: location, value: value ?? '—', normalised: normalised ?? undefined };
}

/** The first finding of the first project from the API; every field is an em dash until it loads or when none exists. */
function KitFindingCard({ state }: { state: Loadable<KitFinding> }) {
  const finding = state.status === 'ready' ? state.value.finding : null;
  const pending = state.status === 'loading' ? '…' : '—';
  const synthetic = state.status === 'ready' && state.value.meta.mode === 'SYNTHETIC';
  const refutations = finding?.refutations ?? [];
  const applicable = refutations.filter((refutation) => refutation.outcome !== 'NOT_APPLICABLE');
  const survived = applicable.filter((refutation) => refutation.outcome === 'CLEARED').length;
  const [left, right] = [finding?.evidence_pair[0], finding?.evidence_pair[1]];
  return (
    <div className="kit-stack watermark-host">
      <StampBand />
      <Watermark mode={synthetic ? 'SYNTHETIC' : 'REAL'} />
      <Card
        title={finding?.observation_text ?? pending}
        eyebrow={synthetic ? 'Synthetic demo - not a measured result' : 'First finding of the first project'}
      >
        <div className="kit-stack">
          <div className="kit-row">
            {finding ? <SeverityBadge severity={finding.severity} /> : <span className="muted">{pending}</span>}
            {finding && <VerdictBadge verdict={finding.verdict} />}
            <span className="muted tnum">confidence {finding ? `${finding.confidence_level} (categorical level, not a probability)` : pending}</span>
          </div>
          <EvidencePair
            left={readingFor(left, finding?.values[0]?.literal, finding?.values[0]?.normalized_decimal ?? undefined)}
            right={readingFor(right, finding?.values[1]?.literal, finding?.values[1]?.normalized_decimal ?? undefined)}
          />
          <p className="muted">{finding?.suggested_action ?? pending}</p>
          <div className="kit-stack">
            <span className="eyebrow">
              {finding ? `Skeptic - survived ${survived} of ${applicable.length} applicable` : `Skeptic - ${pending}`}
            </span>
            <SkepticChips refutations={refutations} />
          </div>
        </div>
      </Card>
    </div>
  );
}

function asLoadable<T>(state: LoadState<T>): Loadable<T> {
  if (state.error !== null) return { status: 'error', message: state.error };
  if (state.data === undefined || state.loading) return { status: 'loading' };
  if (state.data === null) return { status: 'error', message: 'No finding yet: create a workspace and run it.' };
  return { status: 'ready', value: state.data };
}

export function Kit() {
  const firstFinding = asLoadable(useLoad(loadFirstFinding, 'kit-first-finding'));
  return (
    <>
      <section className="band band--sky" aria-labelledby="kit-title">
        <div className="page band__inner">
          <div className="hero">
            <div className="hero__copy">
              <span className="hero__kicker">P0 / L0B - component kit v0</span>
              <h1 id="kit-title" className="display">
                Roadster
              </h1>
              <p className="hero__text">
                Contract-aware DPR validation for NHAI Hackathon 8.0. Every screen is an officer
                workbench: evidence first, citation second, verdict beneath.
              </p>
              <div className="kit-row">
                <Button>Open workbench</Button>
                <ButtonLink href="#tokens" variant="ghost">
                  See design tokens
                </ButtonLink>
              </div>
            </div>
            <div className="hero__art">
              <Ribbon />
              <div className="sticker-cluster" aria-label="Sticker set">
                {STICKERS.map((name, index) => (
                  <Sticker key={name} name={name} tone={name === 'checkmark' ? 'mint' : toneFor(index)} />
                ))}
              </div>
            </div>
          </div>
        </div>
      </section>

      <Marquee text="ASSISTS OFFICERS - NEVER REPLACES - EVERY FINDING MARKED FOR OFFICER REVIEW" />

      <section className="band band--white" aria-labelledby="pillars-title">
        <div className="page band__inner kit-stack">
          <span className="eyebrow">Three pillars</span>
          <h2 id="pillars-title" className="section-title">
            Evidence, precedence, assurance
          </h2>
          <div className="kit-grid">
            <Card tone="sky" title="Evidence" eyebrow="01">
              Two source readings, side by side, with document, page and bounding box. Numbers are
              copied from tokens, never inferred.
            </Card>
            <Card tone="sunburst" title="Precedence" eyebrow="02">
              Clause 1.4 ladder with edition-aware provisions. Deadlocks surface as
              AUTHORITY_CONFLICT, not as a guess.
            </Card>
            <Card tone="gray" title="Assurance" eyebrow="03">
              Accuracy card, coverage certificate and named unreadable pages. Abstaining is a
              first-class outcome.
            </Card>
          </div>
        </div>
      </section>

      <div className="page">
        <section className="kit-section" id="tokens" aria-labelledby="tokens-title">
          <span className="eyebrow">Design tokens</span>
          <h2 id="tokens-title" className="kit-section__title">
            Palette and type
          </h2>
          <p className="muted">
            Named tokens live in <code>ui/src/design/tokens.css</code>. Components consume them; no
            one-off values.
          </p>
          <div className="swatch-grid">
            {SWATCHES.map((swatch) => (
              <div key={swatch.token} className={`swatch ${swatch.className}`}>
                <span>{swatch.label}</span>
                <span className="tnum">{swatch.token}</span>
              </div>
            ))}
          </div>
          <div className="kit-row">
            <span className="badge bg-band-sky">Tailwind bridge: bg-band-sky</span>
            <span className="muted">Generated from the same @theme tokens as tokens.css.</span>
          </div>
          <div className="kit-row">
            <Card size="sm">
              <span className="eyebrow">Display / Bowlby One 200</span>
              <p className="display">Aa</p>
            </Card>
            <Card size="sm">
              <span className="eyebrow">Body / Inter 16</span>
              <p>Officer-readable body text, set with tabular figures.</p>
              <p className="tnum">0123456789</p>
            </Card>
          </div>
        </section>

        <section className="kit-section" aria-labelledby="controls-title">
          <span className="eyebrow">Controls</span>
          <h2 id="controls-title" className="kit-section__title">
            Pills, buttons, cards
          </h2>
          <PillNav items={NAV_ITEMS} label="Kit sections" />
          <div className="kit-row">
            <Button>Filled action</Button>
            <Button variant="ghost">Ghost action</Button>
            <Button size="sm">Small</Button>
            <Button disabled>Disabled</Button>
          </div>
          <div className="kit-grid">
            <Card title="Card / paper" eyebrow="Radius 28">
              Default card on white with a 1px ink outline.
            </Card>
            <Card title="Card / sky" tone="sky" eyebrow="Band">
              Pastel panel for mode or review state, always with text.
            </Card>
            <Card title="Card / ink" tone="ink" eyebrow="Inverted">
              Charcoal controls and dark primary actions.
            </Card>
          </div>
          <div className="kit-row">
            {STICKERS.map((name, index) => (
              <Sticker key={name} name={name} tone={name === 'checkmark' ? 'mint' : toneFor(index)} size="lg" />
            ))}
          </div>
          <div className="kit-row">
            <Sticker name="cone" tone="ember" size="sm" />
            <Sticker name="bridge" tone="violet" size="sm" />
            <Sticker name="km-stone" tone="sunburst" size="sm" />
            <Sticker name="checkmark" tone="mint" size="sm" />
          </div>
        </section>

        <section className="kit-section" aria-labelledby="badges-title">
          <span className="eyebrow">Severity and verdict</span>
          <h2 id="badges-title" className="kit-section__title">
            Badges
          </h2>
          <div className="kit-row">
            {SEVERITIES.map((severity) => (
              <SeverityBadge key={severity} severity={severity} />
            ))}
          </div>
          <div className="kit-row">
            {VERDICTS.map((verdict) => (
              <VerdictBadge key={verdict} verdict={verdict} />
            ))}
          </div>
        </section>

        <section className="kit-section" id="workbench" aria-labelledby="workbench-title">
          <span className="eyebrow">Evidence first</span>
          <h2 id="workbench-title" className="kit-section__title">
            Workbench pieces
          </h2>
          <KitFindingCard state={firstFinding} />
          <LadderDiagram activeKey="B" />
        </section>

        <section className="kit-section" aria-labelledby="states-title">
          <span className="eyebrow">States</span>
          <h2 id="states-title" className="kit-section__title">
            Loading, empty, error
          </h2>
          <div className="kit-grid">
            <StatePanel kind="loading" title="Reading 4 documents" text="Pages typed and claims extracted. This panel is announced politely." />
            <StatePanel
              kind="empty"
              title="No findings match these filters"
              text="Clear a filter or widen the severity range. An empty queue is not a clean project."
              actionLabel="Reset filters"
              onAction={() => undefined}
            />
            <StatePanel
              kind="error"
              title="One page could not be read"
              text="The page is named in the coverage certificate; the run continues with an abstention."
              actionLabel="Open coverage"
              onAction={() => undefined}
            />
          </div>
        </section>

        <section className="kit-section" aria-labelledby="keys-title">
          <span className="eyebrow">Keyboard</span>
          <h2 id="keys-title" className="kit-section__title">
            Review shortcuts
          </h2>
          <div className="kit-row">
            <span className="kbd">J</span>
            <span className="muted">next finding</span>
            <span className="kbd">K</span>
            <span className="muted">previous finding</span>
            <span className="kbd">C</span>
            <span className="muted">confirm</span>
            <span className="kbd">N</span>
            <span className="muted">not useful</span>
          </div>
        </section>
      </div>

      <footer className="band band--charcoal band--tight">
        <div className="page band__inner kit-stack">
          <strong>Prototype; confers no right or preference in any NHAI procurement.</strong>
          <span className="muted">
            Machine-generated observations support officers; they never replace officer judgement.
          </span>
        </div>
      </footer>
    </>
  );
}
