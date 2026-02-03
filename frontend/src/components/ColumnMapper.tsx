'use client';

import { useState, useEffect } from 'react';
import { Check, AlertTriangle, HelpCircle } from 'lucide-react';
import type { ColumnMapping, MappingSuggestion } from '@/lib/types';

interface ColumnMapperProps {
  columns: string[];
  suggestions: Record<string, MappingSuggestion>;
  preview: Record<string, unknown>[];
  onSubmit: (mapping: ColumnMapping) => void;
  onBack: () => void;
  isLoading: boolean;
}

const CANONICAL_FIELDS = [
  { key: 'first_name', label: 'First Name', required: true, description: 'Owner first name (for Road Warrior)' },
  { key: 'last_name', label: 'Last Name', required: false, description: 'Owner last name' },
  { key: 'owner_name', label: 'Owner Name (Full)', required: false, description: 'Full owner name if no separate first/last' },
  { key: 'address', label: 'Address', required: true, description: 'Street address' },
  { key: 'city', label: 'City', required: true, description: 'City name' },
  { key: 'state', label: 'State', required: false, description: 'State (defaults to OK)' },
  { key: 'zip_code', label: 'Zip Code', required: false, description: 'Postal/ZIP code' },
  { key: 'value_or_arv', label: 'Value/ARV', required: false, description: 'Property value or After Repair Value' },
  { key: 'ownership_years', label: 'Ownership Duration', required: false, description: 'Years owned or "X Month" format' },
  { key: 'list_id', label: 'List/Lead Type', required: false, description: 'RESimpli ListId (Auctions, Preforeclosure, etc.)' },
  { key: 'tag_id', label: 'Tags', required: false, description: 'RESimpli TagId (contains auction dates)' },
  { key: 'auction_date', label: 'Auction Date', required: false, description: 'Explicit auction date if available' },
  { key: 'preforeclosure_date', label: 'Preforeclosure Date', required: false, description: 'When preforeclosure was filed' },
  { key: 'list_added_date', label: 'List Added Date', required: false, description: 'Fallback for preforeclosure freshness' },
] as const;

export default function ColumnMapper({
  columns,
  suggestions,
  preview,
  onSubmit,
  onBack,
  isLoading,
}: ColumnMapperProps) {
  const [mapping, setMapping] = useState<Record<string, string | null>>({});

  // Initialize mapping from suggestions
  useEffect(() => {
    const initial: Record<string, string | null> = {};
    for (const field of CANONICAL_FIELDS) {
      const suggestion = suggestions[field.key];
      if (suggestion && suggestion.column && suggestion.confidence >= 60) {
        initial[field.key] = suggestion.column;
      } else {
        initial[field.key] = null;
      }
    }
    setMapping(initial);
  }, [suggestions]);

  const handleChange = (fieldKey: string, value: string) => {
    setMapping((prev) => ({
      ...prev,
      [fieldKey]: value === '' ? null : value,
    }));
  };

  const handleSubmit = () => {
    const columnMapping: ColumnMapping = {
      first_name: mapping.first_name || null,
      last_name: mapping.last_name || null,
      owner_name: mapping.owner_name || null,
      address: mapping.address || null,
      city: mapping.city || null,
      state: mapping.state || null,
      zip_code: mapping.zip_code || null,
      value_or_arv: mapping.value_or_arv || null,
      ownership_years: mapping.ownership_years || null,
      list_id: mapping.list_id || null,
      tag_id: mapping.tag_id || null,
      auction_date: mapping.auction_date || null,
      preforeclosure_date: mapping.preforeclosure_date || null,
      list_added_date: mapping.list_added_date || null,
    };
    onSubmit(columnMapping);
  };

  const isValid = CANONICAL_FIELDS.every((field) => !field.required || mapping[field.key]);

  const getUsedColumns = () => {
    return new Set(Object.values(mapping).filter(Boolean));
  };

  const usedColumns = getUsedColumns();

  return (
    <div className="card">
      <div className="flex items-center justify-between mb-6">
        <div>
          <h2 className="text-xl font-semibold">Map Columns</h2>
          <p className="text-gray-600 text-sm mt-1">
            Match your CSV columns to the required fields
          </p>
        </div>
        <button onClick={onBack} className="btn btn-secondary">
          Back
        </button>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
        {/* Mapping Form */}
        <div className="space-y-4">
          {CANONICAL_FIELDS.map((field) => {
            const suggestion = suggestions[field.key];
            const isHighConfidence = suggestion?.confidence >= 80;
            const isMapped = !!mapping[field.key];

            return (
              <div key={field.key} className="flex items-start gap-4">
                <div className="flex-1">
                  <label className="label flex items-center gap-2">
                    {field.label}
                    {field.required && <span className="text-red-500">*</span>}
                    {!field.required && (
                      <span className="text-gray-400 text-xs">(optional)</span>
                    )}
                  </label>
                  <div className="relative">
                    <select
                      className="select pr-10"
                      value={mapping[field.key] || ''}
                      onChange={(e) => handleChange(field.key, e.target.value)}
                    >
                      <option value="">-- Not mapped --</option>
                      {columns.map((col) => (
                        <option
                          key={col}
                          value={col}
                          disabled={usedColumns.has(col) && mapping[field.key] !== col}
                        >
                          {col}
                          {suggestion?.column === col && ` (suggested)`}
                        </option>
                      ))}
                    </select>
                    <div className="absolute right-10 top-1/2 -translate-y-1/2">
                      {isMapped && (
                        <Check className="w-4 h-4 text-green-600" />
                      )}
                      {!isMapped && field.required && (
                        <AlertTriangle className="w-4 h-4 text-amber-500" />
                      )}
                    </div>
                  </div>
                  {suggestion?.column && suggestion.confidence > 0 && (
                    <p className="text-xs text-gray-500 mt-1">
                      {isHighConfidence ? (
                        <span className="text-green-600">
                          Auto-mapped with {suggestion.confidence}% confidence
                        </span>
                      ) : (
                        <span>
                          Suggested: &quot;{suggestion.column}&quot; ({suggestion.confidence}% match)
                        </span>
                      )}
                    </p>
                  )}
                </div>
                <div className="pt-7">
                  <HelpCircle
                    className="w-4 h-4 text-gray-400 cursor-help"
                    title={field.description}
                  />
                </div>
              </div>
            );
          })}
        </div>

        {/* Preview */}
        <div>
          <h3 className="font-medium mb-3">Data Preview</h3>
          <div className="overflow-auto max-h-[500px] border rounded-lg">
            <table className="text-xs w-full">
              <thead className="bg-gray-50 sticky top-0">
                <tr>
                  {columns.slice(0, 6).map((col) => (
                    <th key={col} className="px-2 py-2 text-left font-medium text-gray-700 border-b">
                      {col.length > 15 ? col.slice(0, 15) + '...' : col}
                    </th>
                  ))}
                  {columns.length > 6 && (
                    <th className="px-2 py-2 text-left font-medium text-gray-500 border-b">
                      +{columns.length - 6} more
                    </th>
                  )}
                </tr>
              </thead>
              <tbody>
                {preview.slice(0, 5).map((row, idx) => (
                  <tr key={idx}>
                    {columns.slice(0, 6).map((col) => (
                      <td key={col} className="px-2 py-2 border-b border-gray-100 truncate max-w-[150px]">
                        {String(row[col] ?? '')}
                      </td>
                    ))}
                    {columns.length > 6 && <td className="px-2 py-2 border-b border-gray-100">...</td>}
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      </div>

      <div className="mt-8 flex justify-end">
        <button
          onClick={handleSubmit}
          disabled={!isValid || isLoading}
          className="btn btn-primary flex items-center gap-2"
        >
          {isLoading ? (
            <>
              <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white" />
              Processing...
            </>
          ) : (
            <>
              <Check className="w-4 h-4" />
              Score Leads
            </>
          )}
        </button>
      </div>
    </div>
  );
}
