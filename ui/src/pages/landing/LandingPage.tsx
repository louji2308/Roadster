import { Link } from 'react-router-dom';
import { StatePanel } from '../../components/kit';
import { TemplateScreen } from './template/TemplateScreen';
import { chromeOverrides, modeLabel, projectText, watermarkMode } from './template/chrome';
import { useProjects, useServerMeta } from './template/serverState';
import type { TextOverrides } from './template/types';
import { draftingTable } from './template/screens/the-drafting-table';
import { howDprIsRead } from './template/screens/how-a-dpr-is-read';
import homeHero from '../../assets/home-hero.webp';

export function LandingPage() {
  const meta = useServerMeta();
  const projects = useProjects();
  const mode = modeLabel(meta);
  const chrome = { mode, projectLabel: projectText(projects) };
  const watermark = watermarkMode(meta);

  const drafting: TextOverrides = {
    ...chromeOverrides(draftingTable, chrome.mode, chrome.projectLabel),
    t22: <Link to="/workbench">Open dashboard   →</Link>,
    t23: <a href="#how-a-dpr-is-read">How a DPR is read</a>,
    t24: null,
    t25: null,
    t26: null,
  };

  const howRead: TextOverrides = {
    ...chromeOverrides(howDprIsRead, chrome.mode, chrome.projectLabel),
    t53: <Link to="/workbench">Open dashboard   →</Link>,
  };

  return (
    <>
      {meta.status === 'error' && (
        <div className="page band--white">
          <StatePanel kind="error" title="API unreachable" text={meta.message} />
        </div>
      )}
      <div className="tpl-stage">
        <TemplateScreen
          label="The drafting table"
          spec={draftingTable}
          text={drafting}
          mode={watermark}
          layout="landing"
        >
          <div aria-hidden="true" style={{ position: 'absolute', left: 732, top: 129, width: 648, height: 558, background: '#faf8f3' }} />
          <img
            src={homeHero}
            alt="Roadster home page illustration"
            style={{ position: 'absolute', left: 732, top: 225, width: 648, height: 365, objectFit: 'cover' }}
          />
        </TemplateScreen>
        <TemplateScreen
          id="how-a-dpr-is-read"
          label="How a DPR is read"
          spec={howDprIsRead}
          text={howRead}
          mode={watermark}
          layout="landing"
        />
      </div>
    </>
  );
}
