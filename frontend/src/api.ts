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

async function requestJson<T>(path: string, options?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      'Content-Type': 'application/json',
      ...(options?.headers || {}),
    },
    ...options,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errData = await res.json();
      if (errData?.detail) message = String(errData.detail);
    } catch {
      // ignore json parse error
    }
    throw new Error(message);
  }
  return res.json() as Promise<T>;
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
  use_demo: boolean;
}): Promise<ScopeCompareResponse> {
  return requestJson<ScopeCompareResponse>('/api/scope-guard/compare', {
    method: 'POST',
    body: JSON.stringify(params),
  });
}
