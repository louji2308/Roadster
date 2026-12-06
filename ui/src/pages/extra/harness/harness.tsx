// Dev-only mount for the extra screens, used by tests/e2e/route-f.spec.ts. Not part of the build.
// `?route=<path>` selects the screen; App.tsx wiring is done separately by the orchestrator.
import { StrictMode } from 'react';
import { createRoot } from 'react-dom/client';
import { MemoryRouter, Route, Routes } from 'react-router-dom';
import '../../../design/fonts';
import '../../../index.css';
import { TemplateDataProvider } from '../../../App';
import {
  BlindFirstAssessmentPage,
  EmptyDashboardPage,
  ManualInspectionPage,
  PresenterControlsPage,
  ValleyApproachSummaryPage,
  WorkspaceDashboardPage,
} from '..';

const route = new URLSearchParams(window.location.search).get('route') ?? '/dashboard';

const root = document.getElementById('root');
if (!root) {
  throw new Error('Root element #root is missing');
}

createRoot(root).render(
  <StrictMode>
    <MemoryRouter initialEntries={[route]}>
      <TemplateDataProvider>
        <main>
          <Routes>
            <Route path="/dashboard" element={<WorkspaceDashboardPage />} />
            <Route path="/dashboard/empty" element={<EmptyDashboardPage />} />
            <Route path="/presenter" element={<PresenterControlsPage />} />
            <Route path="/summary" element={<ValleyApproachSummaryPage />} />
            <Route path="/inspection" element={<ManualInspectionPage />} />
            <Route path="/blind-first" element={<BlindFirstAssessmentPage />} />
          </Routes>
        </main>
      </TemplateDataProvider>
    </MemoryRouter>
  </StrictMode>,
);
