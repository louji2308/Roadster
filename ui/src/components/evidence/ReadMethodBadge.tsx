import type { ReadMethod } from '../../api/readMethod';
import './readMethod.css';

/** How a reading was taken from its source, with its read level. The note is the title text. */
export function ReadMethodBadge({ method }: { method: ReadMethod }) {
  return (
    <span className="read-method" data-level={method.level} title={method.note}>
      <span className="read-method__label">{method.label}</span>
      <span className="read-method__level">{method.level}</span>
    </span>
  );
}
