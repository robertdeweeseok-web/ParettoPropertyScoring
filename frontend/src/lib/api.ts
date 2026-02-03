import axios from 'axios';
import type {
  ColumnMapping,
  FilterOptions,
  Preset,
  ScoreResponse,
  ScoringConfig,
  UploadResponse,
} from './types';

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API_BASE,
});

// Upload
export async function uploadCSV(file: File): Promise<UploadResponse> {
  const formData = new FormData();
  formData.append('file', file);

  const response = await api.post<UploadResponse>('/api/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
  });

  return response.data;
}

// Mapping
export async function suggestMapping(columns: string[]) {
  const response = await api.post('/api/mapping/suggest', columns);
  return response.data;
}

export async function validateMapping(mapping: Record<string, string | null>) {
  const response = await api.post('/api/mapping/validate', mapping);
  return response.data;
}

// Scoring
export async function scoreLeads(
  fileId: string,
  mapping: ColumnMapping,
  configName?: string
): Promise<ScoreResponse> {
  const response = await api.post<ScoreResponse>('/api/score', {
    file_id: fileId,
    mapping,
    config_name: configName,
  });

  return response.data;
}

export async function filterResults(
  fileId: string,
  filters: FilterOptions
): Promise<ScoreResponse> {
  const response = await api.post<ScoreResponse>(`/api/filter?file_id=${fileId}`, filters);
  return response.data;
}

// Export
export function getExportUrl(fileId: string, format: 'full' | 'roadwarrior' = 'full'): string {
  return `${API_BASE}/api/export/${fileId}?format=${format}`;
}

export async function exportResults(fileId: string, filters?: FilterOptions): Promise<Blob> {
  const response = await api.post(
    '/api/export',
    { file_id: fileId, filters },
    { responseType: 'blob' }
  );
  return response.data;
}

export async function exportRoadWarrior(fileId: string, filters?: FilterOptions): Promise<Blob> {
  const response = await api.post(
    '/api/export/roadwarrior',
    { file_id: fileId, filters },
    { responseType: 'blob' }
  );
  return response.data;
}

// Presets
export async function getPresets(): Promise<Preset[]> {
  const response = await api.get<{ presets: Preset[] }>('/api/presets');
  return response.data.presets;
}

export async function getPreset(name: string): Promise<Preset> {
  const response = await api.get<Preset>(`/api/presets/${name}`);
  return response.data;
}

export async function getDefaultConfig(): Promise<{ config: ScoringConfig }> {
  const response = await api.get('/api/presets/default');
  return response.data;
}

export async function createPreset(name: string, config: ScoringConfig): Promise<Preset> {
  const response = await api.post<Preset>('/api/presets', { name, config });
  return response.data;
}

export async function updatePreset(name: string, config: ScoringConfig): Promise<Preset> {
  const response = await api.put<Preset>(`/api/presets/${name}`, { config });
  return response.data;
}

export async function deletePreset(name: string): Promise<void> {
  await api.delete(`/api/presets/${name}`);
}

// Health
export async function healthCheck(): Promise<boolean> {
  try {
    await api.get('/api/health');
    return true;
  } catch {
    return false;
  }
}
