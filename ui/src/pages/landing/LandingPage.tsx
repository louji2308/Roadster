import { Link } from 'react-router-dom';
import { StatePanel } from '../../components/kit';
import { TemplateScreen } from './template/TemplateScreen';
import { chromeOverrides, modeLabel, watermarkMode } from './template/chrome';
import { useServerMeta } from './template/serverState';
import type { TextOverrides } from './template/types';
import { draftingTable } from './template/screens/the-drafting-table';

export function LandingPage() {
  const meta = useServerMeta();
  const mode = modeLabel(meta);
  const watermark = watermarkMode(meta);

  const drafting: TextOverrides = {
    ...chromeOverrides(draftingTable, mode, ''),
    t4: null,
    t5: null,
    t7: null,
    t8: null,
    t10: null,
    t14: null,
    t22: <Link to="/intake">New workspace →</Link>,
    t23: <Link to="/workbench">Open workbench</Link>,
    t24: null,
    t25: null,
    t26: null,
    t44: null,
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
        />
      </div>
    </>
  );
}
