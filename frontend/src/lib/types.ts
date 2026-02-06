// API Types

export interface MappingSuggestion {
  column: string | null;
  confidence: number;
  required: boolean;
}

export interface UploadResponse {
  file_id: string;
  columns: string[];
  row_count: number;
  preview: Record<string, unknown>[];
  suggestions: Record<string, MappingSuggestion>;
}

export interface ColumnMapping {
  first_name: string | null;
  last_name: string | null;
  owner_name: string | null;
  address: string | null;
  city: string | null;
  state: string | null;
  zip_code: string | null;
  value_or_arv: string | null;
  ownership_years: string | null;
  list_id: string | null;
  tag_id: string | null;
  auction_date: string | null;
  preforeclosure_date: string | null;
  list_added_date: string | null;
}

export interface SummaryStats {
  total_rows: number;
  lead_type_counts: Record<string, number>;
  score_stats: {
    min: number;
    median: number;
    max: number;
  };
  territory_counts: Record<number, number>;
  territory_cities: Record<number, string[]>;
  duplicates_removed: number;
  available_routes: string[];
}

export interface ScoreResponse {
  results: ScoredLead[];
  summary: SummaryStats;
}

export interface ScoredLead {
  first_name?: string;
  last_name?: string;
  owner_name?: string;
  address: string;
  city: string;
  state?: string;
  zip_code?: string;
  value_or_arv?: number;
  ownership_years?: number;
  list_id?: string;
  tag_id?: string;
  auction_date?: string;
  preforeclosure_date?: string;
  list_added_date?: string;
  Territory_Priority: number;
  Lead_Type: 'AUCTION' | 'PREFORECLOSURE' | 'OTHER';
  Days_To_Auction?: number;
  Days_Since_Preforeclosure?: number;
  Urgency_Pts: number;
  Ownership_Pts: number;
  Location_Pts: number;
  Value_Pts: number;
  Penalty_Pts: number;
  Knock_Score: number;
  [key: string]: unknown;
}

export interface FilterOptions {
  territories?: number[];
  lead_types?: string[];
  routes?: string[];
  top_n?: number;
  top_percent?: number;
  max_per_territory?: number;
}

export interface Preset {
  id: number;
  name: string;
  config: ScoringConfig;
  created_at: string;
  updated_at: string;
}

export interface ScoringConfig {
  urgency_tiers: {
    foreclosure: { max_days: number; points: number }[];
    foreclosure_past: number;
    preforeclosure: { max_days: number; points: number }[];
    preforeclosure_no_date: number;
  };
  ownership_tiers: { min_years: number; points: number }[];
  value_bands: { min: number; max: number; points: number }[];
  penalty: { threshold: number; points: number };
  territory_priorities: Record<string, unknown>;
  default_territory_priority: number;
  location_points: Record<string, number>;
}

// UI State Types

export type AppStep = 'upload' | 'mapping' | 'results';

export interface AppState {
  step: AppStep;
  fileId: string | null;
  columns: string[];
  preview: Record<string, unknown>[];
  suggestions: Record<string, MappingSuggestion>;
  mapping: ColumnMapping;
  results: ScoredLead[];
  summary: SummaryStats | null;
  filters: FilterOptions;
  selectedPreset: string;
}
