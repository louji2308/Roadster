import { Link } from 'react-router-dom';
import {
  Card,
  Marquee,
  Ribbon,
  StampBand,
  Sticker,
  Watermark,
} from '../../components/kit';

const SECTIONS = [
  { to: '/intake', label: 'Intake', blurb: 'Load the package, check headers and page readability.' },
  { to: '/workbench', label: 'Workbench', blurb: 'Findings with two readings side by side and the verdict beneath.' },
  { to: '/coverage', label: 'Coverage', blurb: 'Which pages were read, which were not, and why.' },
  { to: '/accuracy', label: 'Accuracy', blurb: 'The scoreboard, misses included, from recorded runs only.' },
  { to: '/rules', label: 'Rules', blurb: 'Rule cards with provenance and their refutation history.' },
  { to: '/spine', label: 'Spine', blurb: 'The chainage spine every claim is placed on.' },
  { to: '/unmapped', label: 'Unmapped', blurb: 'Headers the normaliser could not map yet.' },
  { to: '/kit', label: 'Kit', blurb: 'The component kit and design tokens behind every screen.' },
];

export function LandingPage() {
  return (
    <>
      <section className="band band--sky" aria-labelledby="landing-title">
        <div className="page band__inner">
          <div className="hero">
            <div className="hero__copy">
              <span className="hero__kicker">Roadster - DPR validation prototype</span>
              <h1 id="landing-title" className="display">
                Check the DPR against its contract
              </h1>
              <p className="hero__text">
                Roadster reads a Detailed Project Report, lays each claim on a chainage spine and
                tests it against the governing contract. It assists the officer. It never approves,
                rejects or acts on its own.
              </p>
              <div className="kit-row">
                <Link to="/workbench" className="btn btn--filled">
                  Open workbench
                </Link>
                <Link to="/intake" className="btn btn--ghost">
                  Start intake
                </Link>
              </div>
            </div>
            <div className="hero__art">
              <Ribbon label="Roadster" />
              <div className="sticker-cluster" aria-label="Sticker set">
                <Sticker name="magnifier" tone="blue" />
                <Sticker name="scales" tone="sunburst" />
                <Sticker name="checkmark" tone="mint" />
                <Sticker name="road-sign" tone="ember" size="sm" />
                <Sticker name="km-stone" tone="lavender" size="sm" />
              </div>
            </div>
          </div>
        </div>
      </section>

      <Marquee text="ASSISTS OFFICERS - NEVER REPLACES - EVERY FINDING MARKED FOR OFFICER REVIEW" />

      <section className="band band--white" aria-labelledby="landing-pillars">
        <div className="page band__inner kit-stack">
          <span className="eyebrow">How it works</span>
          <h2 id="landing-pillars" className="section-title">
            Evidence, precedence, assurance
          </h2>
          <div className="kit-grid">
            <Card tone="sky" title="Evidence" eyebrow="01">
              Two source readings with document, page and bounding box. Numbers are copied from
              tokens, never inferred.
            </Card>
            <Card tone="sunburst" title="Precedence" eyebrow="02">
              Edition-aware provisions and the Clause 1.4 ladder decide which source governs.
              Deadlocks surface as AUTHORITY_CONFLICT.
            </Card>
            <Card tone="gray" title="Assurance" eyebrow="03">
              An accuracy card with misses and a coverage certificate naming every unread page.
              Abstaining is a first-class outcome.
            </Card>
          </div>
        </div>
      </section>

      <div className="page">
        <section className="kit-section" aria-labelledby="landing-screens">
          <span className="eyebrow">Screens</span>
          <h2 id="landing-screens" className="kit-section__title">
            Go to a screen
          </h2>
          <nav aria-label="Screens" className="kit-grid">
            {SECTIONS.map((section) => (
              <Link key={section.to} to={section.to} className="card card--sm">
                <span className="card__title">{section.label}</span>
                <span className="muted">{section.blurb}</span>
              </Link>
            ))}
          </nav>
        </section>

        <section className="kit-section" aria-labelledby="landing-status">
          <span className="eyebrow">Demo output</span>
          <h2 id="landing-status" className="kit-section__title">
            Synthetic only
          </h2>
          <div className="kit-stack watermark-host">
            <StampBand />
            <Watermark mode="SYNTHETIC" />
            <p>
              Results shown on this prototype come from synthetic packages and are never mixed with
              real results.
            </p>
          </div>
          <p className="muted">
            Prototype; confers no right or preference in any NHAI procurement.
          </p>
        </section>
      </div>
    </>
  );
}
