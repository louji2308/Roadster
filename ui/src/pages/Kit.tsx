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
import type { Refutation } from '../components/kit';

const NAV_ITEMS = [
  { to: '/kit', label: 'Kit' },
  { to: '/kit#tokens', label: 'Tokens' },
  { to: '/kit#workbench', label: 'Workbench' },
];

const REFUTATIONS: Refutation[] = [
  { test: 'T1', outcome: 'CLEARED', note: 'No unit mismatch after normalisation' },
  { test: 'T2', outcome: 'CLEARED' },
  { test: 'T3', outcome: 'DOWNGRADED', note: 'Second read disagreed on one digit' },
  { test: 'T4', outcome: 'NOT_APPLICABLE' },
  { test: 'T5', outcome: 'CLEARED' },
  { test: 'T6', outcome: 'RECLASSIFIED' },
  { test: 'T7', outcome: 'CLEARED' },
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

export function Kit() {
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
              <span className="eyebrow">Display / Antonio 200</span>
              <p className="display">Aa</p>
            </Card>
            <Card size="sm">
              <span className="eyebrow">Body / Inter 16</span>
              <p>Officer-readable body text with tabular figures: 3,500 / 3.500 / 12.40.</p>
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
          <div className="kit-stack watermark-host">
            <StampBand />
            <Watermark mode="SYNTHETIC" />
            <Card
              title="Shoulder width differs between Schedule B and Chapter 6"
              eyebrow="Synthetic demo - not a measured result"
            >
              <div className="kit-stack">
                <div className="kit-row">
                  <SeverityBadge severity="MAJOR" />
                  <VerdictBadge verdict="CONFLICT" />
                  <span className="muted tnum">confidence 0.82</span>
                </div>
                <EvidencePair
                  left={{
                    document: 'Schedule B',
                    locator: 'sheet 1, row 4',
                    value: '3,500 mm',
                    normalised: '3.500 m',
                    basis: 'EXISTING',
                  }}
                  right={{
                    document: 'Chapter 6',
                    locator: 'p. 2, clause 6.3',
                    value: '3.5 m',
                    normalised: '3.500 m',
                    basis: 'DESIGN',
                  }}
                />
                <p className="muted">
                  Schedule B states 3,500 mm; Chapter 6 states 3.5 m. The difference is shown, not
                  hidden.
                </p>
                <div className="kit-stack">
                  <span className="eyebrow">Skeptic - survived 5 of 7 applicable</span>
                  <SkepticChips refutations={REFUTATIONS} />
                </div>
              </div>
            </Card>
          </div>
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
