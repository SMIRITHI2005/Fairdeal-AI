import axios from "axios";
import type {
  AnalyticsFilters,
  DashboardSummary,
  DataHealthSummary,
  FairnessLabResponse,
  FairnessSimulationResponse,
  FindingDetailResponse,
  FindingSummary,
  TrendPoint,
} from "../types";

const TOKEN_STORAGE_KEY = "fairdeal_token";
const USER_STORAGE_KEY = "fairdeal_user";

export const apiClient = axios.create({
  baseURL: "/api/v1",
  timeout: 30000,
});

apiClient.interceptors.request.use((config) => {
  const token = sessionStorage.getItem(TOKEN_STORAGE_KEY);
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

export const authStorage = {
  getToken: () => sessionStorage.getItem(TOKEN_STORAGE_KEY),
  getUser: () => {
    const raw = sessionStorage.getItem(USER_STORAGE_KEY);
    return raw ? JSON.parse(raw) : null;
  },
  saveSession: (token: string, user: { username: string; full_name: string; role: string }) => {
    sessionStorage.setItem(TOKEN_STORAGE_KEY, token);
    sessionStorage.setItem(USER_STORAGE_KEY, JSON.stringify(user));
  },
  clearSession: () => {
    sessionStorage.removeItem(TOKEN_STORAGE_KEY);
    sessionStorage.removeItem(USER_STORAGE_KEY);
  },
};

export async function loginManager(username: string, password: string) {
  const { data } = await apiClient.post("/auth/login", { username, password });
  authStorage.saveSession(data.access_token, {
    username: data.username,
    full_name: data.full_name,
    role: data.role,
  });
  return data;
}

export async function fetchDashboardSummary(): Promise<DashboardSummary> {
  const { data } = await apiClient.get("/dashboard/summary");
  return data;
}

export async function fetchDashboardTrends(): Promise<TrendPoint[]> {
  const { data } = await apiClient.get("/dashboard/trends");
  return data.trends;
}

export async function fetchFindings(params: {
  category?: string;
  severity?: string;
  status?: string;
  search?: string;
  page?: number;
  page_size?: number;
}): Promise<{ total: number; page: number; page_size: number; items: FindingSummary[] }> {
  const { data } = await apiClient.get("/findings", { params });
  return data;
}

export async function fetchFindingDetail(findingId: string): Promise<FindingDetailResponse> {
  const { data } = await apiClient.get(`/findings/${findingId}`);
  return data;
}

export async function updateFindingStatus(
  findingId: string,
  status: string,
  comment?: string
): Promise<FindingSummary> {
  const { data } = await apiClient.patch(`/findings/${findingId}/status`, { status, comment });
  return data;
}

export async function addFindingNote(findingId: string, note_text: string) {
  const { data } = await apiClient.post(`/findings/${findingId}/notes`, { note_text });
  return data;
}

export async function fetchAnalyticsFilters(): Promise<AnalyticsFilters> {
  const { data } = await apiClient.get("/analytics/filters");
  return data;
}

export async function fetchFairnessLab(params: {
  product_type: string;
  store_id?: string;
  advisor_id?: string;
  metric: string;
}): Promise<FairnessLabResponse> {
  const { data } = await apiClient.get("/analytics/fairness", { params });
  return data;
}

export async function simulateFairnessPrice(payload: {
  product_type: string;
  reference_price: number;
  store_id?: string;
  coverage_level?: string;
  coverage_term_months?: number;
  vehicle_category?: string;
  financing_type?: string;
  group_by: string;
}): Promise<FairnessSimulationResponse> {
  const { data } = await apiClient.post("/analytics/fairness/simulate", payload);
  return data;
}

export async function fetchDataHealth(): Promise<DataHealthSummary> {
  const { data } = await apiClient.get("/data-health");
  return data;
}

export async function fetchImportHistory() {
  const { data } = await apiClient.get("/data/import-history");
  return data.items;
}

export async function triggerControlledImport(formData?: FormData) {
  const { data } = await apiClient.post("/data/import", formData ?? new FormData());
  return data;
}

export async function triggerEngineRerun() {
  const { data } = await apiClient.post("/analytics/run");
  return data;
}
