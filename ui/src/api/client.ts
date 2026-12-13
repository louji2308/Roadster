import type {
  ApiMeta,
  ChainageSpineResponse,
  RunOverviewResponse,
  AbstentionsResponse,
  CoverageResponse,
  EvidenceCellsResponse,
  Finding,
  FindingListResponse,
  JobAccepted,
  JobResponse,
  PackageManifest,
  Project,
  ProjectListResponse,
  Review,
  ReviewResponse,
  ReviewTrailResponse,
  RuleListResponse,
  RuleRestoreResponse,
  ScoreboardResponse,
  StructureMatrixResponse,
  UnmappedHeadersResponse,
  HeaderMapResponse,
} from './types';

const API_BASE = import.meta.env.VITE_API_BASE ?? 'http://127.0.0.1:8000';

class ApiRequestError extends Error {
  constructor(readonly code: string, message: string) {
    super(`${code}: ${message}`);
  }
}

export function isRouteUnavailable(error: unknown): boolean {
  return error instanceof ApiRequestError && error.code === 'ROUTE_UNAVAILABLE';
}

function requestError(body: unknown, status: number): ApiRequestError {
  const fallback = `Request failed with HTTP ${status}`;
  if (typeof body !== 'object' || body === null) return new ApiRequestError('HTTP_ERROR', fallback);
  const detail = 'detail' in body && typeof body.detail === 'string' ? body.detail.trim() : '';
  const code = 'code' in body && typeof body.code === 'string' ? body.code.trim() : '';
  const message = 'message' in body && typeof body.message === 'string' ? body.message.trim() : '';
  if (status === 404 && !code && !message && detail === 'Not Found') {
    return new ApiRequestError('ROUTE_UNAVAILABLE', fallback);
  }
  return new ApiRequestError(code || 'HTTP_ERROR', message || detail || fallback);
}

export async function errorFrom(response: Response): Promise<Error> {
  const body: unknown = await response.json().catch(() => null);
  return requestError(body, response.status);
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const isForm = init?.body instanceof FormData;
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers: {
      ...(isForm ? {} : { 'Content-Type': 'application/json' }),
      ...(init?.headers ?? {}),
    },
  });
  if (!response.ok) {
    throw await errorFrom(response);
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
  body: { local_path: string },
): Promise<JobAccepted> {
  return request<JobAccepted>(`/api/projects/${encodeURIComponent(projectId)}/import`, {
    method: 'POST',
    body: JSON.stringify(body),
  });
}

/** Uploads one or more zips of a DPR package; reports the bytes sent so far (0 to 1). Rejects with "CODE: message". */
export function uploadPackage(
  projectId: string,
  files: File | File[],
  onProgress?: (fraction: number) => void,
): Promise<PackageManifest> {
  const list = Array.isArray(files) ? files : [files];
  return new Promise((resolve, reject) => {
    const body = new FormData();
    for (const file of list) {
      body.append('file', file, file.name);
    }
    const xhr = new XMLHttpRequest();
    xhr.open('POST', `${API_BASE}/api/projects/${encodeURIComponent(projectId)}/package`);
    xhr.upload.onprogress = (event) => {
      if (onProgress && event.lengthComputable && event.total > 0) {
        onProgress(event.loaded / event.total);
      }
    };
    xhr.onerror = () => reject(new Error('API unreachable: the upload did not reach the server'));
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) {
        resolve(JSON.parse(xhr.responseText) as PackageManifest);
        return;
      }
      let errorBody: unknown = null;
      try {
        errorBody = JSON.parse(xhr.responseText);
      } catch {
        // An unstructured response only has its status.
      }
      reject(requestError(errorBody, xhr.status));
    };
    xhr.send(body);
  });
}

/** The package stored for a workspace. Rejects with "NO_PACKAGE: ..." when none is stored yet. */
export async function getPackage(projectId: string): Promise<PackageManifest> {
  return request<PackageManifest>(`/api/projects/${encodeURIComponent(projectId)}/package`);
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

/** The cited page region as an image. A refusal carries the API's reason. */
export async function fetchEvidenceCrop(claimId: string): Promise<Blob> {
  const response = await fetch(evidenceCropUrl(claimId));
  if (!response.ok) {
    throw await errorFrom(response);
  }
  return response.blob();
}

export async function getEvidenceCells(claimId: string): Promise<EvidenceCellsResponse> {
  return request<EvidenceCellsResponse>(`/api/evidence/${encodeURIComponent(claimId)}/cells`);
}

export async function getCoverage(projectId: string): Promise<CoverageResponse> {
  return request<CoverageResponse>(`/api/projects/${encodeURIComponent(projectId)}/coverage`);
}

export async function getOverview(projectId: string): Promise<RunOverviewResponse> {
  return request<RunOverviewResponse>(`/api/projects/${encodeURIComponent(projectId)}/overview`);
}

/** The saved reviews of the workspace's run, with the officer and time each was saved. */
export async function getReviews(projectId: string): Promise<ReviewTrailResponse> {
  return request<ReviewTrailResponse>(`/api/projects/${encodeURIComponent(projectId)}/reviews`);
}

export async function getAbstentions(projectId: string): Promise<AbstentionsResponse> {
  return request<AbstentionsResponse>(`/api/projects/${encodeURIComponent(projectId)}/abstentions`);
}

export async function getChainageSpine(
  projectId: string,
  findingClaimsOnly = false,
): Promise<ChainageSpineResponse> {
  return request<ChainageSpineResponse>(
    `/api/projects/${encodeURIComponent(projectId)}/chainage-spine${findingClaimsOnly ? '?finding_claims_only=true' : ''}`,
  );
}

export async function getStructureMatrix(projectId: string): Promise<StructureMatrixResponse> {
  return request<StructureMatrixResponse>(`/api/projects/${encodeURIComponent(projectId)}/structure-matrix`);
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

export async function getScoreboard(projectId?: string): Promise<ScoreboardResponse> {
  const suffix = projectId ? `?project_id=${encodeURIComponent(projectId)}` : '';
  return request<ScoreboardResponse>(`/api/assurance/scoreboard${suffix}`);
}

export async function listRules(): Promise<RuleListResponse> {
  return request<RuleListResponse>('/api/rules');
}

export async function restoreRule(ruleId: string): Promise<RuleRestoreResponse> {
  return request<RuleRestoreResponse>(`/api/rules/${encodeURIComponent(ruleId)}/restore`, {
    method: 'POST',
  });
}

export type ExportKind = 'letter' | 'workbook' | 'dashboard';

export function exportUrl(projectId: string, kind: ExportKind): string {
  return `${API_BASE}/api/projects/${encodeURIComponent(projectId)}/export?kind=${kind}`;
}

/** Fetches the real export file. A refusal rejects with the API's "CODE: reason". */
export async function fetchExport(projectId: string, kind: ExportKind): Promise<{ blob: Blob; filename: string }> {
  const response = await fetch(exportUrl(projectId, kind));
  if (!response.ok) {
    throw await errorFrom(response);
  }
  const disposition = response.headers.get('Content-Disposition') ?? '';
  const named = /filename="([^"]+)"/.exec(disposition);
  return {
    blob: await response.blob(),
    filename: named?.[1] ?? `roadster-${kind}.${kind === 'workbook' ? 'xlsx' : 'pdf'}`,
  };
}

/** Saves a fetched export file under its own name. */
export function saveExport(blob: Blob, filename: string): void {
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement('a');
  anchor.href = url;
  anchor.download = filename;
  document.body.appendChild(anchor);
  anchor.click();
  anchor.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 0);
}

/** Fetches the real export file and saves it. A refusal rejects with the API's "CODE: reason". */
export async function downloadExport(projectId: string, kind: ExportKind): Promise<void> {
  const { blob, filename } = await fetchExport(projectId, kind);
  saveExport(blob, filename);
}
