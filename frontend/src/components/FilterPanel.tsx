'use client';

import { useState } from 'react';
import { Filter, X } from 'lucide-react';
import type { FilterOptions } from '@/lib/types';

interface FilterPanelProps {
  availableTerritories: number[];
  availableLeadTypes: string[];
  filters: FilterOptions;
  onFilterChange: (filters: FilterOptions) => void;
}

const TERRITORY_NAMES: Record<number, string> = {
  1: 'SW OKC',
  2: 'Moore',
  3: 'NW OKC',
  4: 'Midwest City',
  5: 'Del City',
  6: 'Newalla',
  7: 'Choctaw',
  8: 'Edmond',
  9: 'Mustang',
  10: 'Norman',
  11: 'El Reno',
  12: 'Noble',
  13: 'Shawnee',
  14: 'Spencer',
  16: 'Other',
};

const LEAD_TYPES = ['AUCTION', 'PREFORECLOSURE', 'OTHER'];

export default function FilterPanel({
  availableTerritories,
  availableLeadTypes,
  filters,
  onFilterChange,
}: FilterPanelProps) {
  const [isExpanded, setIsExpanded] = useState(false);

  const handleTerritoryToggle = (territory: number) => {
    const current = filters.territories || [];
    const updated = current.includes(territory)
      ? current.filter((t) => t !== territory)
      : [...current, territory];
    onFilterChange({ ...filters, territories: updated.length > 0 ? updated : undefined });
  };

  const handleLeadTypeToggle = (type: string) => {
    const current = filters.lead_types || [];
    const updated = current.includes(type)
      ? current.filter((t) => t !== type)
      : [...current, type];
    onFilterChange({ ...filters, lead_types: updated.length > 0 ? updated : undefined });
  };

  const handleTopNChange = (value: string) => {
    const num = value ? parseInt(value, 10) : undefined;
    onFilterChange({ ...filters, top_n: num });
  };

  const handleTopPercentChange = (value: string) => {
    const num = value ? parseFloat(value) : undefined;
    onFilterChange({ ...filters, top_percent: num });
  };

  const handleMaxPerTerritoryChange = (value: string) => {
    const num = value ? parseInt(value, 10) : undefined;
    onFilterChange({ ...filters, max_per_territory: num });
  };

  const clearFilters = () => {
    onFilterChange({});
  };

  const hasFilters =
    (filters.territories?.length ?? 0) > 0 ||
    (filters.lead_types?.length ?? 0) > 0 ||
    filters.top_n ||
    filters.top_percent ||
    filters.max_per_territory;

  return (
    <div className="bg-white rounded-lg shadow-sm border p-4 mb-4">
      <div className="flex items-center justify-between">
        <button
          onClick={() => setIsExpanded(!isExpanded)}
          className="flex items-center gap-2 text-gray-700 hover:text-gray-900"
        >
          <Filter className="w-4 h-4" />
          <span className="font-medium">Filters</span>
          {hasFilters && (
            <span className="bg-blue-100 text-blue-700 px-2 py-0.5 rounded-full text-xs">
              Active
            </span>
          )}
        </button>
        {hasFilters && (
          <button
            onClick={clearFilters}
            className="text-sm text-gray-500 hover:text-gray-700 flex items-center gap-1"
          >
            <X className="w-3 h-3" />
            Clear all
          </button>
        )}
      </div>

      {isExpanded && (
        <div className="mt-4 grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
          {/* Territory Filter */}
          <div>
            <label className="label">Territory</label>
            <div className="space-y-1 max-h-40 overflow-y-auto border rounded-lg p-2">
              {availableTerritories.sort((a, b) => a - b).map((territory) => (
                <label key={territory} className="flex items-center gap-2 text-sm cursor-pointer hover:bg-gray-50 px-1 rounded">
                  <input
                    type="checkbox"
                    checked={filters.territories?.includes(territory) ?? false}
                    onChange={() => handleTerritoryToggle(territory)}
                    className="rounded border-gray-300"
                  />
                  <span>
                    {TERRITORY_NAMES[territory] || `Territory ${territory}`}
                  </span>
                </label>
              ))}
            </div>
          </div>

          {/* Lead Type Filter */}
          <div>
            <label className="label">Lead Type</label>
            <div className="space-y-1 border rounded-lg p-2">
              {(availableLeadTypes.length > 0 ? availableLeadTypes : LEAD_TYPES).map((type) => (
                <label key={type} className="flex items-center gap-2 text-sm cursor-pointer hover:bg-gray-50 px-1 rounded">
                  <input
                    type="checkbox"
                    checked={filters.lead_types?.includes(type) ?? false}
                    onChange={() => handleLeadTypeToggle(type)}
                    className="rounded border-gray-300"
                  />
                  <span className={`badge ${
                    type === 'AUCTION' ? 'badge-auction' :
                    type === 'PREFORECLOSURE' ? 'badge-preforeclosure' :
                    'badge-other'
                  }`}>
                    {type}
                  </span>
                </label>
              ))}
            </div>
          </div>

          {/* Top N / Top % */}
          <div>
            <label className="label">Limit Results</label>
            <div className="space-y-2">
              <div className="flex items-center gap-2">
                <span className="text-sm text-gray-600 w-16">Top N:</span>
                <input
                  type="number"
                  min="1"
                  value={filters.top_n || ''}
                  onChange={(e) => handleTopNChange(e.target.value)}
                  placeholder="e.g., 100"
                  className="input text-sm"
                />
              </div>
              <div className="flex items-center gap-2">
                <span className="text-sm text-gray-600 w-16">Top %:</span>
                <input
                  type="number"
                  min="1"
                  max="100"
                  value={filters.top_percent || ''}
                  onChange={(e) => handleTopPercentChange(e.target.value)}
                  placeholder="e.g., 25"
                  className="input text-sm"
                />
              </div>
            </div>
          </div>

          {/* Cap per Territory */}
          <div>
            <label className="label">Cap per Territory</label>
            <input
              type="number"
              min="1"
              value={filters.max_per_territory || ''}
              onChange={(e) => handleMaxPerTerritoryChange(e.target.value)}
              placeholder="e.g., 50"
              className="input"
            />
            <p className="text-xs text-gray-500 mt-1">
              Maximum leads per territory
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
