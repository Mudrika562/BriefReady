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
const DEFAULT_TIMEOUT_MS = 35000;

async function requestJson<T>(path: string, options?: RequestInit): Promise<T> {
  const controller = new AbortController();
  const timeout = setTimeout(() => controller.abort(), DEFAULT_TIMEOUT_MS);

  try {
    const res = await fetch(`${API_BASE}${path}`, {
      headers: {
        'Content-Type': 'application/json',
        ...(options?.headers || {}),
      },
      signal: controller.signal,
      ...options,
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
      throw new Error(message);
    }
    return (await res.json()) as T;
  } catch (err) {
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new Error(
        'The analysis request timed out. If the Render backend is waking from sleep, please retry in a few seconds.'
      );
    }
    if (err instanceof TypeError) {
      throw new Error(
        'Unable to reach the BriefReady API server. Check your connection or ensure the backend is running.'
      );
    }
    throw err;
  } finally {
    clearTimeout(timeout);
  }
}

export async function fetchHealth(): Promise<HealthResponse> {
  return requestJson<HealthResponse>('/api/health');
}

export async function fetchSamples(): Promise<SampleRequestItem[]> {
  return requestJson<SampleRequestItem[]>('/api/samples');
}

export async function analyzeRequest(params: {
  request_text: string;
  use_demo: boolean;
  sample_id?: string | null;
}): Promise<AnalyzeResponse> {
  return requestJson<AnalyzeResponse>('/api/analyze', {
    method: 'POST',
    body: JSON.stringify(params),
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
  });
}
