import { Navigate, Route, Routes, useParams } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { PillNav } from './components/kit';
import { Kit } from './pages/Kit';
import { LandingPage } from './pages/landing/LandingPage';
import { FindingsWorkbenchPage } from './pages/workbench/FindingsWorkbenchPage';
import { FindingDetailPage } from './pages/workbench/FindingDetailPage';
import { IntakePage } from './pages/intake/IntakePage';
import { CoveragePage } from './pages/coverage/CoveragePage';
import { AccuracyPage } from './pages/accuracy/AccuracyPage';
import { RulesPage } from './pages/rules/RulesPage';
import { SpinePage } from './pages/spine/SpinePage';
import { UnmappedPage } from './pages/unmapped/UnmappedPage';
import { ExportsPage, DraftLetterPage, WorkbookPreviewPage } from './pages/exports/ExportsPage';
const NAV_ITEMS = [
  { to: '/', label: 'Home' },
  { to: '/intake', label: 'Intake' },
  { to: '/workbench', label: 'Workbench' },
  { to: '/coverage', label: 'Coverage' },
  { to: '/accuracy', label: 'Accuracy' },
  { to: '/rules', label: 'Rules' },
  { to: '/spine', label: 'Spine' },
  { to: '/unmapped', label: 'Unmapped' },
  { to: '/kit', label: 'Kit' },
];

function FindingRoute() {
  const { id = '' } = useParams();
  return <FindingDetailPage findingId={id} />;
}

/** The template artboard is 1440px wide. Below that, the whole shell is scaled to fit, so nothing is clipped. */
const ARTBOARD_WIDTH = 1440;

function fitScale(): number {
  return Math.min(1, document.documentElement.clientWidth / ARTBOARD_WIDTH);
}

export function App() {
  const [scale, setScale] = useState(fitScale);

  useEffect(() => {
    const onResize = () => setScale(fitScale());
    const observer = new ResizeObserver(onResize);
    observer.observe(document.documentElement);
    window.addEventListener('resize', onResize);
    return () => {
      observer.disconnect();
      window.removeEventListener('resize', onResize);
    };
  }, []);

  return (
    <div className="app-shell" style={scale < 1 ? { zoom: String(scale) } : undefined}>
      <header className="topbar">
        <div className="review-strip">
          <span>MACHINE-GENERATED — FOR OFFICER REVIEW</span>
        </div>
        <div className="page">
          <span className="brand">Roadster</span>
          <PillNav items={NAV_ITEMS} label="Primary" />
        </div>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/intake" element={<IntakePage />} />
          <Route path="/workbench" element={<FindingsWorkbenchPage />} />
          <Route path="/findings/:id" element={<FindingRoute />} />
          <Route path="/coverage" element={<CoveragePage />} />
          <Route path="/accuracy" element={<AccuracyPage />} />
          <Route path="/rules" element={<RulesPage />} />
          <Route path="/spine" element={<SpinePage />} />
          <Route path="/unmapped" element={<UnmappedPage />} />
          <Route path="/exports" element={<ExportsPage />} />
          <Route path="/exports/letter" element={<DraftLetterPage />} />
          <Route path="/exports/workbook" element={<WorkbookPreviewPage />} />
          <Route path="/kit" element={<Kit />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
