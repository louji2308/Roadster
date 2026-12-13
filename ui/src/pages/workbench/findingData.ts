import {
  getChainageSpine,
  getCoverage,
  getFinding,
  getOverview,
  getPackage,
  getReviews,
  getUnmappedHeaders,
  listFindings,
  listProjects,
  reviewFinding,
} from '../../api/client';
import type { FindingFilter } from '../../api/client';
import { pickWorkspace } from '../../api/workspace';
import type {
  Claim,
  CoverageRecord,
  DocumentCoverageRecord,
  Finding,
  PackageFile,
  Project,
  ReviewResponse,
  ReviewTrailItem,
  RunOverviewResponse,
  UnmappedHeader,
} from '../../api/types';
import { documentNames } from '../../api/labels';
import type { DataMode, ReviewStatus } from '../../design/tokens';
import { chainageLimitsText, type ReasonCode } from './route-b/format';

export const REVIEW_STATUSES: Exclude<ReviewStatus, 'OPEN'>[] = [
  'CONFIRMED',
  'NOT_USEFUL',
  'RESOLVED',
  'FOLLOW_UP',
];

export interface WorkbenchData {
  project: Project;
  mode: DataMode;
  /** Unfiltered findings, in register order. Used for counts and queues. */
  all: Finding[];
  /** Findings matching the current filter. */
  items: Finding[];
  /** Engine candidates in the recorded run; null when no run is recorded. */
  candidates: number | null;
  statusById: Map<string, ReviewStatus>;
  /** Saved reviews by finding id, with the officer and time. Empty when the API has no review trail. */
  reviews: Map<string, ReviewTrailItem>;
  claimsById: Map<string, Claim>;
  coverage: CoverageRecord[];
  /** Per-document coverage of the run; empty when the run reports none. */
  documents: DocumentCoverageRecord[];
  /** Files of the stored package, with page counts when the API reports them. */
  files: PackageFile[];
  /** The project's design chainage as "0+000 to 5+000", or null when the project has no limits. */
  chainage: string | null;
  headers: UnmappedHeader[];
  /** The recorded run's identity from the overview; null when the API does not report one. */
  runId: string | null;
  /** The run overview, shared by the workspace summary and the Run overview section; null when the API has none. */
  overview: RunOverviewResponse | null;
  /** Document id to file name, from the overview. Empty when the overview is unavailable. */
  docNames: Map<string, string>;
}

export interface FindingScreenData {
  project: Project;
  mode: DataMode;
  finding: Finding;
  status: ReviewStatus;
  /** This finding's saved review with its officer and time; null when it has none or the API has no review trail. */
  review: ReviewTrailItem | null;
  /** The finding followed by the next two findings in register order. */
  queue: Finding[];
  claimsById: Map<string, Claim>;
  /** Document id to file name, from the run overview. Empty when the overview is unavailable. */
  docNames: Map<string, string>;
}

async function loadProject(): Promise<Project | null> {
  const { items } = await listProjects();
  return pickWorkspace(items);
}

async function loadStatuses(projectId: string): Promise<Map<string, ReviewStatus>> {
  const lists = await Promise.all(REVIEW_STATUSES.map((status) => listFindings(projectId, { status })));
  const map = new Map<string, ReviewStatus>();
  lists.forEach((list, index) => {
    for (const item of list.items) map.set(item.id, REVIEW_STATUSES[index]);
  });
  return map;
}

/** Saved reviews by finding id. Empty when the API cannot give the trail (an older backend); the screens then say "not recorded". */
async function loadReviews(projectId: string): Promise<Map<string, ReviewTrailItem>> {
  try {
    return new Map((await getReviews(projectId)).items.map((item) => [item.finding_id, item]));
  } catch {
    return new Map();
  }
}

/** The run overview, or null when the API cannot give one (an older backend, or no run). */
async function loadOverview(projectId: string): Promise<RunOverviewResponse | null> {
  try {
    return await getOverview(projectId);
  } catch {
    return null;
  }
}

async function loadPackageFiles(projectId: string): Promise<PackageFile[]> {
  try {
    return (await getPackage(projectId)).files;
  } catch (caught) {
    if (caught instanceof Error && caught.message.startsWith('NO_PACKAGE:')) return [];
    throw caught;
  }
}

const CROSS_DOCUMENT_RULES = new Set(['ATTR-DRIFT', 'PREC-AMBIGUOUS', 'UNIT-MISMATCH']);

/** Older running API versions can still deliver saved serial-number comparisons. */
function isReviewable(finding: Finding, claims: ReadonlyMap<string, Claim>): boolean {
  return !(
    CROSS_DOCUMENT_RULES.has(finding.rule_id)
    && finding.evidence_pair[0].doc_id !== finding.evidence_pair[1].doc_id
    && finding.values.some((value) => claims.get(value.claim_id)?.attribute === 'serial_no')
  );
}

export async function loadWorkbench(filter: FindingFilter): Promise<WorkbenchData | null> {
  const project = await loadProject();
  if (!project) return null;
  const allFindings = listFindings(project.id);
  const [all, items, statusById, reviews, coverage, headers, files, overview] = await Promise.all([
    allFindings,
    Object.values(filter).some(Boolean) ? listFindings(project.id, filter) : allFindings,
    loadStatuses(project.id),
    loadReviews(project.id),
    getCoverage(project.id),
    getUnmappedHeaders(project.id),
    loadPackageFiles(project.id),
    loadOverview(project.id),
  ]);
  const spine = all.items.length === 0 ? { claims: [] } : await getChainageSpine(project.id, true);
  const claimsById = new Map(spine.claims.map((claim) => [claim.id, claim]));
  const reviewable = (finding: Finding) => isReviewable(finding, claimsById);
  return {
    project,
    mode: all.mode,
    all: all.items.filter(reviewable),
    items: items.items.filter(reviewable),
    candidates: all.candidates ?? null,
    statusById,
    reviews,
    claimsById,
    coverage: coverage.records,
    documents: coverage.documents ?? [],
    files,
    chainage: chainageLimitsText(project.chainage_limits_m),
    headers: headers.items,
    runId: overview?.run_id ?? null,
    overview,
    docNames: documentNames(overview?.documents),
  };
}

export async function loadFindingScreen(id: string): Promise<FindingScreenData | null> {
  const project = await loadProject();
  if (!project) return null;
  const [finding, all, statusById, reviews, spine, overview] = await Promise.all([
    getFinding(id),
    listFindings(project.id),
    loadStatuses(project.id),
    loadReviews(project.id),
    getChainageSpine(project.id, true),
    loadOverview(project.id),
  ]);
  const claimsById = new Map(spine.claims.map((claim) => [claim.id, claim]));
  if (!isReviewable(finding, claimsById)) {
    throw new Error('This observation compares document-local row numbers and is closed to review.');
  }
  const items = all.items.filter((item) => isReviewable(item, claimsById));
  const index = items.findIndex((item) => item.id === id);
  const queue = index === -1
    ? [finding]
    : [finding, ...items.slice(index + 1, index + 3)];
  return {
    project,
    mode: finding.mode,
    finding,
    status: statusById.get(id) ?? 'OPEN',
    review: reviews.get(id) ?? null,
    queue,
    claimsById,
    docNames: documentNames(overview?.documents),
  };
}

export async function saveReview(
  findingId: string,
  officer: string,
  status: Exclude<ReviewStatus, 'OPEN'>,
  reason?: ReasonCode,
  remarks?: string,
): Promise<ReviewResponse> {
  return reviewFinding({
    finding_id: findingId,
    officer,
    status,
    reason_code: reason ?? null,
    remarks: remarks?.trim() || null,
    ts: new Date().toISOString(),
  });
}
