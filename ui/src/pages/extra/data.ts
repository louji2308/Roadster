import { useEffect, useState } from 'react';
import { getCoverage, getMeta, getScoreboard, listFindings, listProjects, listRules } from '../../api/client';
import type { ApiMeta, CoverageRecord, Finding, Project, RuleCard, ScoreboardResponse } from '../../api/types';
import { messageOf, type Loadable } from '../landing/template/serverState';

export function useLoad<T>(load: () => Promise<T>, deps: readonly unknown[]): Loadable<T> {
  const [state, setState] = useState<Loadable<T>>({ status: 'loading' });
  useEffect(() => {
    let active = true;
    setState({ status: 'loading' });
    load()
      .then((value) => {
        if (active) setState({ status: 'ready', value });
      })
      .catch((error: unknown) => {
        if (active) setState({ status: 'error', message: messageOf(error) });
      });
    return () => {
      active = false;
    };
  }, deps);
  return state;
}

export interface ProjectIndex {
  meta: ApiMeta;
  projects: Project[];
}

export interface ProjectSnapshot {
  project: Project;
  observations: number;
  reviewed: number;
  findings: Finding[];
  coverage: CoverageRecord[];
}

export interface DashboardData extends ProjectIndex {
  snapshots: ProjectSnapshot[];
}

export interface SelectedData extends ProjectIndex {
  selected: ProjectSnapshot | null;
}

export interface SummaryData extends SelectedData {
  scoreboard: ScoreboardResponse;
}

export interface InspectionData extends SelectedData {
  rules: RuleCard[];
}

export async function loadIndex(): Promise<ProjectIndex> {
  const [meta, list] = await Promise.all([getMeta(), listProjects()]);
  return { meta, projects: list.items };
}

export async function loadSnapshot(project: Project): Promise<ProjectSnapshot> {
  const [findings, coverage] = await Promise.all([listFindings(project.id), getCoverage(project.id)]);
  return {
    project,
    observations: findings.total,
    reviewed: coverage.records.reduce((sum, record) => sum + record.reviewed, 0),
    findings: findings.items,
    coverage: coverage.records,
  };
}

export async function loadDashboard(): Promise<DashboardData> {
  const index = await loadIndex();
  const snapshots = await Promise.all(index.projects.map((project) => loadSnapshot(project)));
  return { ...index, snapshots };
}

/** The requested project when it exists, otherwise the first project in the index. */
export function pickProject(projects: Project[], requested: string | null): Project | null {
  return projects.find((project) => project.id === requested) ?? projects[0] ?? null;
}

export async function loadSelected(requested: string | null): Promise<SelectedData> {
  const index = await loadIndex();
  const project = pickProject(index.projects, requested);
  return { ...index, selected: project ? await loadSnapshot(project) : null };
}

export async function loadSummary(requested: string | null): Promise<SummaryData> {
  const [data, scoreboard] = await Promise.all([loadSelected(requested), getScoreboard()]);
  return { ...data, scoreboard };
}

export async function loadInspection(requested: string | null): Promise<InspectionData> {
  const [data, rules] = await Promise.all([loadSelected(requested), listRules()]);
  return { ...data, rules: rules.items };
}

export function pad2(value: number): string {
  return String(value).padStart(2, '0');
}

export function plural(count: number, one: string, many = `${one}s`): string {
  return count === 1 ? one : many;
}

export function sumBy<T>(items: T[], pick: (item: T) => number): number {
  return items.reduce((sum, item) => sum + pick(item), 0);
}

export function formatRate(value: number | null): string {
  return value === null ? '—' : `${(value * 100).toFixed(1)}%`;
}

/** Sorted unique page numbers as ranges, e.g. "44–45, 47". */
export function formatPageRanges(pages: number[]): string {
  const sorted = [...new Set(pages)].sort((a, b) => a - b);
  const runs: string[] = [];
  for (let start = 0; start < sorted.length; ) {
    let end = start;
    while (end + 1 < sorted.length && sorted[end + 1] === sorted[end] + 1) end += 1;
    runs.push(end === start ? String(sorted[start]) : `${sorted[start]}–${sorted[end]}`);
    start = end + 1;
  }
  return runs.join(', ');
}

export function unreadablePages(records: CoverageRecord[]): number[] {
  return records.flatMap((record) => record.unreadable_pages ?? []);
}
