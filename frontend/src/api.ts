import type {
  AnalyzeResponse,
  BriefResponse,
  HealthResponse,
  InterpretationLabItem,
  RequirementItem,
  SampleRequestItem,
  ScopeCompareResponse,
} from './types';

const API_BASE = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '');
const STANDARD_TIMEOUT_MS = 65000;
const ANALYSIS_TIMEOUT_MS = 75000;

export class ApiError extends Error {
  readonly isTimeout: boolean;
  readonly isNetwork: boolean;
  readonly status?: number;

  constructor(
    message: string,
    opts?: { isTimeout?: boolean; isNetwork?: boolean; status?: number }
  ) {
    super(message);
    this.name = 'ApiError';
    this.isTimeout = Boolean(opts?.isTimeout);
    this.isNetwork = Boolean(opts?.isNetwork);
    this.status = opts?.status;
  }
}

async function requestJson<T>(
  path: string,
  options?: RequestInit & { timeoutMs?: number }
): Promise<T> {
  const timeoutMs = options?.timeoutMs ?? STANDARD_TIMEOUT_MS;
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), timeoutMs);

  const { timeoutMs: _ignored, ...fetchOptions } = options || {};

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      headers: {
        'Content-Type': 'application/json',
        ...(fetchOptions.headers || {}),
      },
      signal: controller.signal,
      ...fetchOptions,
    });

    if (!res.ok) {
      let message = `Request failed (${res.status})`;
      try {
        const errData = await res.json();
        if (Array.isArray(errData?.detail) && errData.detail[0]?.msg) {
          message = String(errData.detail[0].msg).replace(/^Value error,\s*/i, '');
        } else if (errData?.detail) {
          message = String(errData.detail);
        }
      } catch {
        // ignore json parse error
      }
      throw new ApiError(message, { status: res.status });
    }
    return (await res.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) {
      throw err;
    }
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError(
        'The server took too long to respond (Render free-tier cold starts can take up to 50 seconds). Please retry now that the server is waking up.',
        { isTimeout: true }
      );
    }
    if (err instanceof TypeError) {
      throw new ApiError(
        'Unable to reach the BriefReady API server. If the hosted Render backend is waking from sleep, wait a moment and retry.',
        { isNetwork: true }
      );
    }
    throw err;
  } finally {
    clearTimeout(timeout);
  }
}

async function getWithColdStartRetry<T>(path: string, maxAttempts = 2): Promise<T> {
  let lastErr: unknown;
  for (let attempt = 1; attempt <= maxAttempts; attempt += 1) {
    try {
      return await requestJson<T>(path, { timeoutMs: STANDARD_TIMEOUT_MS });
    } catch (err) {
      lastErr = err;
      const retryable =
        err instanceof ApiError && (err.isTimeout || err.isNetwork || (err.status !== undefined && err.status >= 502));
      if (!retryable || attempt >= maxAttempts) {
        throw err;
      }
      await new Promise((resolve) => setTimeout(resolve, 2500));
    }
  }
  throw lastErr;
}

export async function fetchHealth(): Promise<HealthResponse> {
  return getWithColdStartRetry<HealthResponse>('/api/health', 2);
}

export async function fetchSamples(): Promise<SampleRequestItem[]> {
  return getWithColdStartRetry<SampleRequestItem[]>('/api/samples', 2);
}

export async function analyzeRequest(params: {
  request_text: string;
  use_demo: boolean;
  sample_id?: string | null;
}): Promise<AnalyzeResponse> {
  return requestJson<AnalyzeResponse>('/api/analyze', {
    method: 'POST',
    body: JSON.stringify(params),
    timeoutMs: ANALYSIS_TIMEOUT_MS,
  });
}

export async function generateBrief(params: {
  project_title: string;
  client_name: string;
  prepared_by: string;
  original_text: string;
  requirements: RequirementItem[];
  interpretation_lab: InterpretationLabItem[];
  custom_notes: string;
}): Promise<BriefResponse> {
  return requestJson<BriefResponse>('/api/brief/generate', {
    method: 'POST',
    body: JSON.stringify(params),
    timeoutMs: STANDARD_TIMEOUT_MS,
  });
}

export async function compareScope(params: {
  baseline_requirements: RequirementItem[];
  follow_up_message: string;
  agreed_brief_summary?: string[];
  use_demo: boolean;
}): Promise<ScopeCompareResponse> {
  return requestJson<ScopeCompareResponse>('/api/scope-guard/compare', {
    method: 'POST',
    body: JSON.stringify(params),
    timeoutMs: ANALYSIS_TIMEOUT_MS,
  });
}
