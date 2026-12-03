import axios from "axios";

export const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL || "http://127.0.0.1:8000/api/v1",
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem("paimana_token");
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export interface Project {
  id: string;
  external_project_code: string;
  name: string;
  sector: string;
  state: string;
  district?: string;
  original_cost: number;
  revised_cost?: number;
  planned_start?: string;
  planned_end?: string;
  actual_start?: string;
  actual_end?: string;
  status: string;
  is_synthetic: boolean;
}
