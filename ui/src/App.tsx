import { Navigate, Route, Routes } from 'react-router-dom';
import { PillNav } from './components/kit';
import { Kit } from './pages/Kit';
import { Workbench } from './pages/Workbench';
import { FindingDetail } from './pages/FindingDetail';

const NAV_ITEMS = [
  { to: '/', label: 'Home' },
  { to: '/workbench', label: 'Workbench' },
  { to: '/kit', label: 'Kit' },
];

export function App() {
  return (
    <div className="app-shell">
      <header className="topbar">
        <div className="page">
          <span className="brand">Roadster</span>
          <PillNav items={NAV_ITEMS} label="Primary" />
        </div>
      </header>
      <main>
        <Routes>
          <Route path="/" element={<Kit />} />
          <Route path="/workbench" element={<Workbench mode="SYNTHETIC" />} />
          <Route path="/findings/:id" element={<FindingDetail mode="SYNTHETIC" />} />
          <Route path="/kit" element={<Kit />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </main>
    </div>
  );
}
