import type {
  ApiError,
  ApiMeta,
  ChainageSpineResponse,
  CoverageResponse,
  EvidenceCellsResponse,
  Finding,
  FindingListResponse,
  JobAccepted,
  JobResponse,
  Project,
  ProjectListResponse,
  Review,
  ReviewResponse,
  RuleListResponse,
  RuleRestoreResponse,
  ScoreboardResponse,
  UnmappedHeadersResponse,
  HeaderMapResponse,
} from './types';

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://127.0.0.1:8000';

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      'Content-Type': 'application/json',
      ...(init?.headers ?? {}),
    },
  });
  if (!response.ok) {
    let detail: ApiError = {
      code: 'HTTP_ERROR',
      message: `Request failed with ${response.status}`,
      detail: null,
    };
    try {
      detail = (await response.json()) as ApiError;
    } catch {
      // Response was not JSON; keep the fallback.
    }
    throw new Error(`${detail.code}: ${detail.message}`);
  }
  if (response.status === 204) {
    return undefined as T;
  }
  return (await response.json()) as T;
}

export async function getMeta(): Promise<ApiMeta> {
  return request<ApiMeta>('/api/meta');
}

export async function listProjects(): Promise<ProjectListResponse> {
  return request<ProjectListResponse>('/api/projects');
}

export async function createProject(project: Project): Promise<Project> {
  return request<Project>('/api/projects', {
    method: 'POST',
    body: JSON.stringify(project),
  });
}

export async function importProject(
  projectId: string,
  body: { local_path?: string; synthetic_seed?: number },
): Promise<JobAccepted> {
  return request<JobAccepted>(`/api/projects/${encodeURIComponent(projectId)}/import`, {
    method: 'POST',
    body: JSON.stringify(body),
  });
}

export async function runProject(projectId: string): Promise<JobAccepted> {
  return request<JobAccepted>(`/api/projects/${encodeURIComponent(projectId)}/run`, {
    method: 'POST',
  });
}

export async function getJob(jobId: string): Promise<JobResponse> {
  return request<JobResponse>(`/api/jobs/${encodeURIComponent(jobId)}`);
}

export interface FindingFilter {
  severity?: string;
  verdict?: string;
  rule?: string;
  status?: string;
  q?: string;
}

export async function listFindings(
  projectId: string,
  filters: FindingFilter = {},
): Promise<FindingListResponse> {
  const params = new URLSearchParams();
  for (const [key, value] of Object.entries(filters)) {
    if (value) {
      params.set(key, value);
    }
  }
  const suffix = params.toString();
  return request<FindingListResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/findings${suffix ? `?${suffix}` : ''}`,
  );
}

export async function getFinding(findingId: string): Promise<Finding> {
  return request<Finding>(`/api/findings/${encodeURIComponent(findingId)}`);
}

export async function reviewFinding(review: Review): Promise<ReviewResponse> {
  return request<ReviewResponse>(`/api/findings/${encodeURIComponent(review.finding_id)}/review`, {
    method: 'POST',
    body: JSON.stringify(review),
  });
}

export function evidenceCropUrl(claimId: string): string {
  return `${API_BASE}/api/evidence/${encodeURIComponent(claimId)}/crop`;
}

export async function getEvidenceCells(claimId: string): Promise<EvidenceCellsResponse> {
  return request<EvidenceCellsResponse>(`/api/evidence/${encodeURIComponent(claimId)}/cells`);
}

export async function getCoverage(projectId: string): Promise<CoverageResponse> {
  return request<CoverageResponse>(`/api/projects/${encodeURIComponent(projectId)}/coverage`);
}

export async function getChainageSpine(projectId: string): Promise<ChainageSpineResponse> {
  return request<ChainageSpineResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/chainage-spine`,
  );
}

export async function getUnmappedHeaders(projectId: string): Promise<UnmappedHeadersResponse> {
  return request<UnmappedHeadersResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/unmapped-headers`,
  );
}

export async function mapUnmappedHeader(
  projectId: string,
  observedHeader: string,
  canonicalField: string,
): Promise<HeaderMapResponse> {
  return request<HeaderMapResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/unmapped-headers/map`,
    {
      method: 'POST',
      body: JSON.stringify({
        observed_header: observedHeader,
        canonical_field: canonicalField,
      }),
    },
  );
}

export async function getScoreboard(): Promise<ScoreboardResponse> {
  return request<ScoreboardResponse>('/api/assurance/scoreboard');
}

export async function listRules(): Promise<RuleListResponse> {
  return request<RuleListResponse>('/api/rules');
}

export async function restoreRule(ruleId: string): Promise<RuleRestoreResponse> {
  return request<RuleRestoreResponse>(`/api/rules/${encodeURIComponent(ruleId)}/restore`, {
    method: 'POST',
  });
}

export function exportUrl(projectId: string, kind: 'letter' | 'workbook'): string {
  return `${API_BASE}/api/projects/${encodeURIComponent(projectId)}/export?kind=${kind}`;
}
