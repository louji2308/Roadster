import { Navigate, Route, Routes } from 'react-router-dom';
import { PillNav } from './components/kit';
import { Kit } from './pages/Kit';

const NAV_ITEMS = [
  { to: '/kit', label: 'Kit' },
  { to: '/kit#tokens', label: 'Tokens' },
  { to: '/kit#evidence', label: 'Evidence' },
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
          <Route path="/" element={<Navigate to="/kit" replace />} />
          <Route path="/kit" element={<Kit />} />
          <Route path="*" element={<Navigate to="/kit" replace />} />
        </Routes>
      </main>
    </div>
  );
}
