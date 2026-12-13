import { Link } from 'react-router-dom';
import { StampBand, StatePanel } from '../../components/kit';
import { modeLabel } from './template/chrome';
import { useServerMeta } from './template/serverState';
import './landing.css';
import pipeline from '../../assets/roadster-pipeline.webp';

const STEPS: { to: string; label: string; text: string }[] = [
  { to: '/intake', label: 'Intake', text: 'Create a workspace, add the DPR package, and confirm each file type.' },
  { to: '/workbench', label: 'Workbench', text: 'Review each finding with its evidence side by side.' },
  { to: '/coverage', label: 'Coverage', text: 'See what was checked, what was unreadable, and what was left unassessed.' },
  { to: '/accuracy', label: 'Accuracy', text: 'Officer-verified precision only. Recall is stated as the server states it.' },
  { to: '/rules', label: 'Rules', text: 'The rule registry, with the source and grade of each provision.' },
  { to: '/unmapped', label: 'Unmapped', text: 'Headers the normaliser could not map, for an officer to choose a field.' },
  { to: '/exports', label: 'Exports', text: 'The draft review letter and the review workbook, marked for officer review.' },
];

export function LandingPage() {
  const meta = useServerMeta();
  const mode = modeLabel(meta);

  return (
    <section className="page" aria-label="Home">
      <StampBand />
      {meta.status === 'error' && <StatePanel kind="error" title="API unreachable" text={meta.message} />}
      <div className="page__inner home">
        <div className="home-top">
          <div className="home-copy">
            <h1 className="home-title">Roadster</h1>
            <p className="home-lede">
              A local workbench for officer review of highway DPR packages. It reads the package, checks the
              schedules against the rules, and shows the evidence for every result. Every result is
              machine-generated and needs an officer's decision.
            </p>
            <p className="muted">Data mode: {mode}</p>
            <div className="intake-actions">
              <Link className="btn btn--filled" to="/intake?new=1">New workspace</Link>
              <Link className="btn btn--ghost" to="/workbench">Open workbench</Link>
            </div>
          </div>
          <img
            className="home-hero"
            src={pipeline}
            alt="Diagram of the Roadster review pipeline: upload, extract, claim ledger, rule engines, refutation, findings, evidence review and export."
          />
        </div>
        <h2 className="home-section">How the review works</h2>
        <ol className="home-cards">
          {STEPS.map((step) => (
            <li key={step.to} className="home-card">
              <Link to={step.to} className="home-card__link">{step.label}</Link>
              <p>{step.text}</p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
