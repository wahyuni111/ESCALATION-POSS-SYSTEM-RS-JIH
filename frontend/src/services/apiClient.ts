import { LabTestRecord, RiskLevel, WardRoom } from '../types/clinical';

const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/$/, '') || 'http://localhost:8080/api/v1';

export interface BackendHealthStatus {
  backendOnline: boolean;
  mlConnected: boolean;
}

export interface MLPredictionResponse {
  success: boolean;
  model_name: string;
  predicted_risk_level: RiskLevel;
  confidence: number;
  probabilities: Record<string, number>;
  detected_param: string;
  recommended_scenario_id: string;
  sla_target: string;
  recommended_urgent_action: string;
  recommended_independent_action: string;
  inference_source: string;
}

export interface LabPredictPayload {
  pemeriksaan: string;
  hasil: string;
  satuan: string;
  age?: number;
  gender?: string;
  shift?: string;
}

export interface MLModelCVSummary {
  model: string;
  accuracy_mean: number;
  accuracy_std: number;
  macro_f1_mean: number;
  macro_f1_std: number;
  recall_l3_mean: number;
  recall_l4_mean: number;
}

export interface MLHoldoutRow {
  versi: string;
  accuracy: number;
  macro_f1: number;
  recall_level_3: number;
  recall_level_4: number;
}

export interface MLMetricsReport {
  source?: string;
  selected_production_model: string;
  best_inner_cv_macro_f1: number;
  best_hyperparameters: Record<string, string | number | boolean | null>;
  five_fold_cv_summary: MLModelCVSummary[];
  holdout_comparison: MLHoldoutRow[];
}

async function fetchWithTimeout(url: string, options: RequestInit = {}, timeoutMs = 4500) {
  const controller = new AbortController();
  const timer = window.setTimeout(() => controller.abort(), timeoutMs);
  try {
    return await fetch(url, { ...options, signal: controller.signal });
  } finally {
    window.clearTimeout(timer);
  }
}

export async function checkBackendHealth(): Promise<BackendHealthStatus> {
  try {
    const res = await fetchWithTimeout(`${API_BASE_URL}/health`, { method: 'GET' }, 2500);
    if (!res.ok) return { backendOnline: false, mlConnected: false };
    const json = await res.json();
    return {
      backendOnline: Boolean(json?.success),
      mlConnected: Boolean(json?.data?.ml_service_connected),
    };
  } catch {
    return { backendOnline: false, mlConnected: false };
  }
}

export async function fetchRoomsFromBackend(): Promise<WardRoom[]> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/rooms`, { method: 'GET' }, 4500);
  if (!res.ok) {
    throw new Error(`HTTP ${res.status} saat mengambil data kamar dari backend`);
  }
  const json = await res.json();
  return Array.isArray(json?.data) ? json.data : [];
}

export async function fetchLabReportsFromBackend(): Promise<LabTestRecord[]> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/lab/dispatch`, { method: 'GET' }, 4500);
  if (!res.ok) {
    throw new Error(`HTTP ${res.status} saat mengambil riwayat lab dari backend`);
  }
  const json = await res.json();
  return Array.isArray(json?.data) ? json.data : [];
}

export async function fetchMLMetricsFromBackend(): Promise<MLMetricsReport | null> {
  try {
    const res = await fetchWithTimeout(`${API_BASE_URL}/ml/metrics`, { method: 'GET' }, 4500);
    if (!res.ok) return null;
    const json = await res.json();
    return (json?.data as MLMetricsReport) ?? null;
  } catch {
    return null;
  }
}

export async function predictRiskWithBackend(
  payload: LabPredictPayload
): Promise<MLPredictionResponse | null> {
  try {
    const res = await fetchWithTimeout(
      `${API_BASE_URL}/predict`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      },
      4500
    );
    if (!res.ok) return null;
    const json = await res.json();
    return json?.data ?? null;
  } catch {
    return null;
  }
}

export async function syncLabDispatchToBackend(
  payload: Record<string, unknown>
): Promise<WardRoom | null> {
  try {
    const res = await fetchWithTimeout(
      `${API_BASE_URL}/lab/dispatch`,
      {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload),
      },
      4500
    );
    if (!res.ok) return null;
    const json = await res.json();
    return (json?.data as WardRoom) ?? null;
  } catch {
    return null;
  }
}

export async function deleteRoomFromBackend(roomId: string): Promise<boolean> {
  try {
    const res = await fetchWithTimeout(
      `${API_BASE_URL}/rooms/${encodeURIComponent(roomId)}`,
      { method: 'DELETE' },
      3500
    );
    return res.ok;
  } catch {
    return false;
  }
}

export async function clearNormalRoomsFromBackend(): Promise<number> {
  try {
    const res = await fetchWithTimeout(
      `${API_BASE_URL}/rooms/clear-normal`,
      { method: 'POST' },
      3500
    );
    if (!res.ok) return 0;
    const json = await res.json();
    return Number(json?.data?.removed ?? 0);
  } catch {
    return 0;
  }
}

export async function normalizeRoomInBackend(roomId: string): Promise<WardRoom | null> {
  try {
    const res = await fetchWithTimeout(
      `${API_BASE_URL}/rooms/${encodeURIComponent(roomId)}/normalize`,
      { method: 'POST' },
      3500
    );
    if (!res.ok) return null;
    const json = await res.json();
    return (json?.data as WardRoom) ?? null;
  } catch {
    return null;
  }
}

export async function deleteLabRecordFromBackend(
  recordId: string,
  resetRoom = true
): Promise<boolean> {
  try {
    const res = await fetchWithTimeout(
      `${API_BASE_URL}/lab/dispatch/${encodeURIComponent(recordId)}?resetRoom=${resetRoom ? 'true' : 'false'}`,
      { method: 'DELETE' },
      3500
    );
    return res.ok;
  } catch {
    return false;
  }
}

export async function resetBackendData(): Promise<{
  rooms: WardRoom[];
  labRecords: LabTestRecord[];
} | null> {
  try {
    const res = await fetchWithTimeout(`${API_BASE_URL}/reset`, { method: 'POST' }, 4500);
    if (!res.ok) return null;
    const json = await res.json();
    return {
      rooms: Array.isArray(json?.data?.rooms) ? json.data.rooms : [],
      labRecords: Array.isArray(json?.data?.labRecords) ? json.data.labRecords : [],
    };
  } catch {
    return null;
  }
}
