'use client';

import { useState, useCallback } from 'react';
import { Download, RefreshCw, ArrowLeft } from 'lucide-react';
import FileUpload from '@/components/FileUpload';
import ColumnMapper from '@/components/ColumnMapper';
import ResultsTable from '@/components/ResultsTable';
import SummaryStats from '@/components/SummaryStats';
import FilterPanel from '@/components/FilterPanel';
import PresetManager from '@/components/PresetManager';
import ConfigEditor from '@/components/ConfigEditor';
import { uploadCSV, scoreLeads, filterResults, exportResults, exportRoadWarrior } from '@/lib/api';
import type {
  AppStep,
  ColumnMapping,
  FilterOptions,
  MappingSuggestion,
  ScoredLead,
  SummaryStats as SummaryStatsType,
} from '@/lib/types';

export default function Home() {
  // App state
  const [step, setStep] = useState<AppStep>('upload');
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Upload state
  const [fileId, setFileId] = useState<string | null>(null);
  const [columns, setColumns] = useState<string[]>([]);
  const [preview, setPreview] = useState<Record<string, unknown>[]>([]);
  const [suggestions, setSuggestions] = useState<Record<string, MappingSuggestion>>({});

  // Results state
  const [results, setResults] = useState<ScoredLead[]>([]);
  const [allTerritories, setAllTerritories] = useState<number[]>([]);
  const [allLeadTypes, setAllLeadTypes] = useState<string[]>([]);
  const [territoryCities, setTerritoryCities] = useState<Record<number, string[]>>({});
  const [availableRoutes, setAvailableRoutes] = useState<string[]>([]);
  const [summary, setSummary] = useState<SummaryStatsType | null>(null);
  const [filters, setFilters] = useState<FilterOptions>({});
  const [selectedPreset, setSelectedPreset] = useState('default');
  const [exportFilename, setExportFilename] = useState('');

  // Handle file upload
  const handleUpload = useCallback(async (file: File) => {
    setIsLoading(true);
    setError(null);

    try {
      const response = await uploadCSV(file);
      setFileId(response.file_id);
      setColumns(response.columns);
      setPreview(response.preview);
      setSuggestions(response.suggestions);
      setStep('mapping');
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Failed to upload file';
      setError(message);
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Handle column mapping submission
  const handleMappingSubmit = useCallback(
    async (mapping: ColumnMapping) => {
      if (!fileId) return;

      setIsLoading(true);
      setError(null);

      try {
        const response = await scoreLeads(fileId, mapping, selectedPreset);
        setResults(response.results);
        setSummary(response.summary);
        // Store all available territories and lead types from unfiltered results
        setAllTerritories([...new Set(response.results.map((r: ScoredLead) => r.Territory_Priority))]);
        setAllLeadTypes([...new Set(response.results.map((r: ScoredLead) => r.Lead_Type))]);
        setTerritoryCities(response.summary.territory_cities || {});
        setAvailableRoutes(response.summary.available_routes || []);
        setFilters({});
        setStep('results');
      } catch (err: unknown) {
        const message = err instanceof Error ? err.message : 'Failed to score leads';
        setError(message);
      } finally {
        setIsLoading(false);
      }
    },
    [fileId, selectedPreset]
  );

  // Handle filter changes
  const handleFilterChange = useCallback(
    async (newFilters: FilterOptions) => {
      if (!fileId) return;

      setFilters(newFilters);

      // If filters are empty, show all results
      const hasFilters = Object.values(newFilters).some(
        (v) => v !== undefined && (Array.isArray(v) ? v.length > 0 : true)
      );

      if (!hasFilters) {
        // Re-score to get full results
        return;
      }

      try {
        const response = await filterResults(fileId, newFilters);
        setResults(response.results);
        setSummary(response.summary);
      } catch (err) {
        console.error('Failed to filter:', err);
      }
    },
    [fileId]
  );

  // Get filename for export (use custom name or default)
  const getExportFilename = useCallback((prefix: string, extension: string) => {
    if (exportFilename.trim()) {
      // Remove any existing extension and add the correct one
      const baseName = exportFilename.replace(/\.(csv|xlsx)$/i, '');
      return `${baseName}.${extension}`;
    }
    return `${prefix}_${fileId?.slice(0, 8)}.${extension}`;
  }, [exportFilename, fileId]);

  // Handle export (full data)
  const handleExport = useCallback(async () => {
    if (!fileId) return;

    try {
      const blob = await exportResults(fileId, filters);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = getExportFilename('scored_leads', 'csv');
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error('Failed to export:', err);
    }
  }, [fileId, filters, getExportFilename]);

  // Handle Road Warrior export
  const handleRoadWarriorExport = useCallback(async () => {
    if (!fileId) return;

    try {
      const blob = await exportRoadWarrior(fileId, filters);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = getExportFilename('roadwarrior', 'csv');
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error('Failed to export Road Warrior:', err);
    }
  }, [fileId, filters, getExportFilename]);

  // Reset to start
  const handleReset = useCallback(() => {
    setStep('upload');
    setFileId(null);
    setColumns([]);
    setPreview([]);
    setSuggestions({});
    setResults([]);
    setAllTerritories([]);
    setAllLeadTypes([]);
    setTerritoryCities({});
    setAvailableRoutes([]);
    setSummary(null);
    setFilters({});
    setExportFilename('');
    setError(null);
  }, []);

  // Use stored territories/lead types (not derived from filtered results)
  const availableTerritories = allTerritories;
  const availableLeadTypes = allLeadTypes;

  return (
    <div>
      {/* Progress Steps */}
      <div className="flex items-center gap-4 mb-8">
        {['upload', 'mapping', 'results'].map((s, idx) => (
          <div key={s} className="flex items-center">
            <div
              className={`
                w-8 h-8 rounded-full flex items-center justify-center font-medium text-sm
                ${step === s ? 'bg-blue-600 text-white' :
                  (step === 'mapping' && s === 'upload') || (step === 'results' && s !== 'results')
                    ? 'bg-green-600 text-white'
                    : 'bg-gray-200 text-gray-600'}
              `}
            >
              {idx + 1}
            </div>
            <span
              className={`ml-2 font-medium ${
                step === s ? 'text-gray-900' : 'text-gray-500'
              }`}
            >
              {s === 'upload' ? 'Upload' : s === 'mapping' ? 'Map Columns' : 'Results'}
            </span>
            {idx < 2 && (
              <div className="w-8 h-0.5 bg-gray-200 mx-4" />
            )}
          </div>
        ))}
      </div>

      {/* Step Content */}
      {step === 'upload' && (
        <FileUpload
          onUpload={handleUpload}
          isLoading={isLoading}
          error={error}
        />
      )}

      {step === 'mapping' && (
        <ColumnMapper
          columns={columns}
          suggestions={suggestions}
          preview={preview}
          onSubmit={handleMappingSubmit}
          onBack={handleReset}
          isLoading={isLoading}
        />
      )}

      {step === 'results' && summary && (
        <div>
          {/* Header */}
          <div className="flex items-center justify-between mb-6">
            <button
              onClick={handleReset}
              className="btn btn-secondary flex items-center gap-2"
            >
              <ArrowLeft className="w-4 h-4" />
              New Upload
            </button>
            <div className="flex items-center gap-3">
              <PresetManager
                selectedPreset={selectedPreset}
                onPresetChange={setSelectedPreset}
              />
              <ConfigEditor presetName={selectedPreset} />
              <input
                type="text"
                value={exportFilename}
                onChange={(e) => setExportFilename(e.target.value)}
                placeholder="Export filename..."
                className="input w-40 text-sm"
              />
              <button
                onClick={handleExport}
                className="btn btn-secondary flex items-center gap-2"
              >
                <Download className="w-4 h-4" />
                Export Full
              </button>
              <button
                onClick={handleRoadWarriorExport}
                className="btn btn-primary flex items-center gap-2"
              >
                <Download className="w-4 h-4" />
                Road Warrior
              </button>
            </div>
          </div>

          {/* Summary */}
          <SummaryStats summary={summary} />

          {/* Filters */}
          <FilterPanel
            availableTerritories={availableTerritories}
            availableLeadTypes={availableLeadTypes}
            territoryCities={territoryCities}
            availableRoutes={availableRoutes}
            filters={filters}
            onFilterChange={handleFilterChange}
          />

          {/* Results Table */}
          <div className="card">
            <ResultsTable data={results} />
          </div>
        </div>
      )}
    </div>
  );
}
