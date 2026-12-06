import { NavLink } from 'react-router-dom';

export interface PillNavItem {
  to: string;
  label: string;
}

export interface PillNavProps {
  items: PillNavItem[];
  label?: string;
}

export function PillNav({ items, label = 'Primary' }: PillNavProps) {
  return (
    <nav aria-label={label}>
      <ul className="pill-nav__list">
        {items.map((item) => (
          <li key={item.to}>
            <NavLink to={item.to} className="pill-nav__link">
              {item.label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  );
}
