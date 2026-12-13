import type { Anchor } from './types';

/**
 * How each reading was taken from its source. This file is the one place the mapping lives.
 * Extractor strings come from the backend: `pdfplumber`, `pdfplumber-text`, `title-block` and `openpyxl`
 * (roadster/extract, roadster/engines), `kml` (roadster/engines/kmz/claims.py), and the two OCR
 * engines, `tesseract-ocr` and `paddle-ocr` (roadster/extract/ocr.py PRIMARY_ENGINE and SECOND_ENGINE,
 * set as the anchor's extractor by `_as_read` in roadster/pipeline/extract.py).
 * Confidence constants follow roadster/ledger/confidence.py.
 */

export const EXACT_TEXT = 1.0;
export const TEXT_WITHOUT_POSITION = 0.8;
export const INFERRED_GRID = 0.6;

export type ReadLevel = 'HIGH' | 'MEDIUM' | 'LOW';

export interface ReadMethod {
  label: string;
  level: ReadLevel;
  note: string;
}

const EPSILON = 1e-9;

function same(a: number, b: number): boolean {
  return Math.abs(a - b) < EPSILON;
}

/** HIGH at confidence 1.0, MEDIUM at 0.8 or above, LOW below. A category, never a percentage. */
function levelOf(confidence: number): ReadLevel {
  if (confidence >= EXACT_TEXT - EPSILON) return 'HIGH';
  if (confidence >= TEXT_WITHOUT_POSITION - EPSILON) return 'MEDIUM';
  return 'LOW';
}

const OCR_EXTRACTORS: readonly string[] = ['tesseract-ocr', 'paddle-ocr'];

/** True unless the anchor is a page position with no area, which no region can be drawn from. */
function hasPosition(anchor: Anchor): boolean {
  const location = anchor.location;
  if (!('page' in location)) return true;
  const [x0 = 0, top = 0, x1 = 0, bottom = 0] = location.bbox;
  return x1 > x0 && bottom > top;
}

/**
 * How the reading was taken. A page reading whose position has no area is stated as such and cannot
 * be HIGH: the extractor's confidence says the text is exact, not that its place on the page is known.
 */
export function readMethodOf(anchor: Anchor): ReadMethod {
  const method = baseReadMethod(anchor);
  if (hasPosition(anchor)) return method;
  return {
    label: method.label === 'PDF text, position known' ? 'PDF text, no position recorded' : method.label,
    level: method.level === 'HIGH' ? 'MEDIUM' : method.level,
    note: `${method.note} No position on the page was recorded for it, so no page region can be shown.`,
  };
}

function baseReadMethod(anchor: Anchor): ReadMethod {
  const { extractor, confidence } = anchor;

  if (extractor === 'pdfplumber') {
    if (same(confidence, EXACT_TEXT)) {
      return {
        label: 'PDF text, position known',
        level: levelOf(confidence),
        note: 'The value was read from the PDF text layer, at a position on the page.',
      };
    }
    if (same(confidence, TEXT_WITHOUT_POSITION)) {
      return {
        label: 'PDF text, position not known',
        level: levelOf(confidence),
        note: 'The value was read from PDF text whose position on the page is not known.',
      };
    }
    if (same(confidence, INFERRED_GRID)) {
      return {
        label: 'Inferred grid: the page has no ruling and the table was read from how words line up',
        level: levelOf(confidence),
        note: 'The page has no ruling, so the table was inferred from how the words line up; read the cell as a reading, not a copy.',
      };
    }
    return {
      label: 'PDF text',
      level: levelOf(confidence),
      note: 'The value was read from PDF text; its confidence is not one of the named readings.',
    };
  }

  if (extractor === 'pdfplumber-text') {
    return {
      label: 'PDF prose sentence',
      level: levelOf(confidence),
      note: 'The sentence was read from the text layer of the PDF.',
    };
  }

  if (extractor === 'title-block') {
    return {
      label: 'Drawing title block',
      level: levelOf(confidence),
      note: 'The value was read from the title block of the drawing.',
    };
  }

  if (extractor === 'openpyxl') {
    return {
      label: 'Workbook cell',
      level: levelOf(confidence),
      note: 'The value was read from a cell of the workbook.',
    };
  }

  if (extractor === 'kml') {
    return {
      label: 'Map placemark',
      level: levelOf(confidence),
      note: 'The value was read from a placemark in the map file.',
    };
  }

  if (OCR_EXTRACTORS.includes(extractor)) {
    return {
      label: `OCR read (${extractor})`,
      level: levelOf(confidence),
      note: 'The value was read by optical character recognition from a scanned page, by the engine named; it is not a text-layer copy.',
    };
  }

  return {
    label: extractor,
    level: 'LOW',
    note: 'The reading comes from an extractor this view does not name; the extractor string is shown as given.',
  };
}
