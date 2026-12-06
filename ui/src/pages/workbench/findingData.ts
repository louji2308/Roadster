import { getFinding, listFindings, listProjects } from '../../api/client';
import type { FindingFilter } from '../../api/client';
import type { Finding } from '../../api/types';
import type { DataMode } from '../../design/tokens';
import { UI_FIXTURES } from '../../fixtures';

export type FindingSource = 'PIPELINE' | 'FIXTURE';

export interface FindingsResult {
  items: Finding[];
  source: FindingSource;
  mode: DataMode;
  error?: string;
}

export interface FindingResult {
  finding: Finding;
  source: FindingSource;
  mode: DataMode;
}

export function fixtureFindings(): Finding[] {
  return UI_FIXTURES.filter((fixture) => fixture.kind === 'finding').map(
    (fixture) => fixture.payload as unknown as Finding,
  );
}

function matchesFilter(finding: Finding, filter: FindingFilter): boolean {
  if (filter.severity && finding.severity !== filter.severity) return false;
  if (filter.verdict && finding.verdict !== filter.verdict) return false;
  if (filter.rule && finding.rule_id !== filter.rule) return false;
  if (filter.q) {
    const haystack = `${finding.observation_text} ${finding.values.map((v) => v.literal).join(' ')}`;
    if (!haystack.toLowerCase().includes(filter.q.toLowerCase())) return false;
  }
  return true;
}

function fixtureResult(filter: FindingFilter, error?: string): FindingsResult {
  return {
    items: fixtureFindings().filter((finding) => matchesFilter(finding, filter)),
    source: 'FIXTURE',
    mode: 'SYNTHETIC',
    error,
  };
}

export async function loadFindings(filter: FindingFilter): Promise<FindingsResult> {
  try {
    const { items: projects } = await listProjects();
    const projectId = projects[0]?.id;
    if (!projectId) return fixtureResult(filter);
    const response = await listFindings(projectId, filter);
    const unfiltered = !Object.values(filter).some(Boolean);
    if (response.total === 0 && unfiltered) return fixtureResult(filter);
    return { items: response.items, source: 'PIPELINE', mode: response.mode };
  } catch (error) {
    return fixtureResult(filter, error instanceof Error ? error.message : 'API unreachable');
  }
}

export async function loadFinding(id: string): Promise<FindingResult> {
  try {
    const finding = await getFinding(id);
    return { finding, source: 'PIPELINE', mode: finding.mode };
  } catch (error) {
    const fixture = fixtureFindings().find((item) => item.id === id);
    if (fixture) return { finding: fixture, source: 'FIXTURE', mode: 'SYNTHETIC' };
    throw error;
  }
}
