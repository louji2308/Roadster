import { Link, matchPath, NavLink, useLocation } from 'react-router-dom';

export interface PillNavItem {
  to: string;
  label: string;
  /** Other route patterns this item stands for, so it reads as the current page there too (for example a finding under Workbench). */
  alsoActiveFor?: readonly string[];
}

export interface PillNavProps {
  items: PillNavItem[];
  label?: string;
}

export function PillNav({ items, label = 'Primary' }: PillNavProps) {
  const { pathname } = useLocation();
  return (
    <nav aria-label={label}>
      <ul className="pill-nav__list">
        {items.map((item) => {
          // A page under this item (a finding under Workbench) shows the item as the current page too.
          const underItem = item.alsoActiveFor?.some((pattern) => matchPath(pattern, pathname)) ?? false;
          return (
            <li key={item.to}>
              {underItem ? (
                <Link to={item.to} className="pill-nav__link" aria-current="page">
                  {item.label}
                </Link>
              ) : (
                <NavLink to={item.to} className="pill-nav__link">
                  {item.label}
                </NavLink>
              )}
            </li>
          );
        })}
      </ul>
    </nav>
  );
}
