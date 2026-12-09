import { Link } from 'react-router-dom';
import { StatePanel, Watermark } from '../../components/kit';
import { modeLabel, watermarkMode } from './template/chrome';
import { useServerMeta } from './template/serverState';

export function LandingPage() {
  const meta = useServerMeta();
  const mode = modeLabel(meta);
  const watermark = watermarkMode(meta);

  return (
    <>
      {meta.status === 'error' && (
        <div className="page band--white">
          <StatePanel kind="error" title="API unreachable" text={meta.message} />
        </div>
      )}
      <section className="page band--white" aria-label="Home">
        <div className="page__inner">
          <p className="muted">Data mode: {mode}</p>
          <div className="intake-actions">
            <Link className="btn btn--filled" to="/intake">New workspace</Link>
            <Link className="btn btn--ghost" to="/workbench">Open workbench</Link>
          </div>
        </div>
        {watermark && <Watermark mode={watermark} />}
      </section>
    </>
  );
}
