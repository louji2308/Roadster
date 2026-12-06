import { createContext, useContext } from 'react';

export interface TemplateData {
  projectCode: string | null;
  firstFindingId: string | null;
}

export const EMPTY_TEMPLATE_DATA: TemplateData = { projectCode: null, firstFindingId: null };

export const TemplateDataContext = createContext<TemplateData>(EMPTY_TEMPLATE_DATA);

export function useTemplateData(): TemplateData {
  return useContext(TemplateDataContext);
}

const UNKNOWN = '—';

/**
 * Replaces the template's sample copy with live values. Anything the API does not
 * provide (project name, revision, page counts) becomes an em dash, never a sample value.
 */
export function bindSampleCopy(text: string, data: TemplateData): string {
  let out = text;
  if (/DEMO-A/.test(out)) out = out.replace(/DEMO-A/g, data.projectCode ?? UNKNOWN);
  if (/EASTBANK CORRIDOR|Eastbank corridor/i.test(out)) out = out.replace(/EASTBANK CORRIDOR|Eastbank corridor/gi, data.projectCode ?? UNKNOWN);
  if (/REV 02|Revision 02|rev 02/i.test(out)) out = out.replace(/REV 02|Revision 02|rev 02/gi, 'REV ' + UNKNOWN);
  if (/\d+\s*\/\s*120\b|\b120 pages|\bof 120\b|\b120 classified/i.test(out)) out = UNKNOWN;
  if (/0173/.test(out)) out = out.replace(/0173/g, data.firstFindingId ? data.firstFindingId.slice(0, 4) : UNKNOWN);
  out = out.replace(/MACHINE-GENERATED\s*\/\s*FOR OFFICER REVIEW/g, 'MACHINE-GENERATED \u2014 FOR OFFICER REVIEW');
  return out;
}