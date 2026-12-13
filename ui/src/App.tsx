import { matchPath, Navigate, Route, Routes, useLocation, useMatch, useParams } from 'react-router-dom';
import { useEffect, useState } from 'react';
import { PillNav } from './components/kit';
import { LandingPage } from './pages/landing/LandingPage';
import { FindingsWorkbenchPage } from './pages/workbench/FindingsWorkbenchPage';
import { FindingDetailPage } from './pages/workbench/FindingDetailPage';
import { IntakePage } from './pages/intake/IntakePage';
import { CoveragePage } from './pages/coverage/CoveragePage';
import { AccuracyPage } from './pages/accuracy/AccuracyPage';
import { RulesPage } from './pages/rules/RulesPage';
import { UnmappedPage } from './pages/unmapped/UnmappedPage';
import { MatrixPage } from './pages/matrix/MatrixPage';
import { ExportsPage, DraftLetterPage, WorkbookPreviewPage } from './pages/exports/ExportsPage';
const NAV_ITEMS = [
  { to: '/', label: 'Home' },
  { to: '/intake', label: 'Intake' },
  { to: '/workbench', label: 'Workbench', alsoActiveFor: ['/findings/:id'] },
  { to: '/coverage', label: 'Coverage' },
  { to: '/accuracy', label: 'Accuracy' },
  { to: '/rules', label: 'Rules' },
  { to: '/unmapped', label: 'Unmapped' },
  { to: '/matrix', label: 'Matrix' },
  { to: '/exports', label: 'Exports' },
];

/** One document title per route, so the tab and the history say where the officer is. */
const ROUTE_TITLES: readonly (readonly [string, string])[] = [
  ['/', 'Home'],
  ['/intake', 'Intake'],
  ['/workbench', 'Workbench'],
  ['/findings/:id', 'Finding'],
  ['/coverage', 'Coverage record'],
  ['/accuracy', 'Accuracy'],
  ['/rules', 'Rule registry'],
  ['/unmapped', 'Unmapped headers'],
  ['/matrix', 'Structure comparison'],
  ['/exports', 'Reports and exports'],
  ['/exports/letter', 'Draft review letter'],
  ['/exports/workbook', 'Review workbook'],
];

export function routeTitle(pathname: string): string {
  for (const [pattern, title] of ROUTE_TITLES) {
    const matched = matchPath({ path: pattern, end: true }, pathname);
    if (!matched) continue;
    const id = matched.params.id;
    return id ? `${title} ${id.slice(0, 10)} · Roadster` : `${title} · Roadster`;
  }
  return 'Roadster';
}

function useRouteTitle() {
  const { pathname } = useLocation();
  useEffect(() => {
    document.title = routeTitle(pathname);
  }, [pathname]);
}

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
  useRouteTitle();
  const [scale, setScale] = useState(fitScale);
  const intakeActive = useMatch('/intake') !== null;
  const [intakeVisited, setIntakeVisited] = useState(intakeActive);

  useEffect(() => {
    if (intakeActive) setIntakeVisited(true);
  }, [intakeActive]);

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
        {(intakeVisited || intakeActive) && (
          <div hidden={!intakeActive}>
            <IntakePage active={intakeActive} />
          </div>
        )}
        <Routes>
          <Route path="/" element={<LandingPage />} />
          <Route path="/intake" element={null} />
          <Route path="/workbench" element={<FindingsWorkbenchPage />} />
          <Route path="/findings/:id" element={<FindingRoute />} />
          <Route path="/coverage" element={<CoveragePage />} />
          <Route path="/accuracy" element={<AccuracyPage />} />
          <Route path="/rules" element={<RulesPage />} />
          <Route path="/unmapped" element={<UnmappedPage />} />
          <Route path="/matrix" element={<MatrixPage />} />
          <Route path="/exports" element={<ExportsPage />} />
          <Route path="/exports/letter" element={<DraftLetterPage />} />
          <Route path="/exports/workbook" element={<WorkbookPreviewPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
