'use client';

import { BarChart3, MapPin, Clock, DollarSign } from 'lucide-react';
import type { SummaryStats as SummaryStatsType } from '@/lib/types';

interface SummaryStatsProps {
  summary: SummaryStatsType;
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

export default function SummaryStats({ summary }: SummaryStatsProps) {
  const { total_rows, lead_type_counts, score_stats, territory_counts } = summary;

  // Sort territories by count
  const sortedTerritories = Object.entries(territory_counts)
    .sort(([, a], [, b]) => b - a)
    .slice(0, 10);

  return (
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
      {/* Total Leads */}
      <div className="card">
        <div className="flex items-center gap-3">
          <div className="p-2 bg-blue-100 rounded-lg">
            <BarChart3 className="w-5 h-5 text-blue-600" />
          </div>
          <div>
            <p className="text-sm text-gray-600">Total Leads</p>
            <p className="text-2xl font-bold">{total_rows.toLocaleString()}</p>
          </div>
        </div>
      </div>

      {/* Lead Types */}
      <div className="card">
        <div className="flex items-center gap-3 mb-3">
          <div className="p-2 bg-amber-100 rounded-lg">
            <Clock className="w-5 h-5 text-amber-600" />
          </div>
          <p className="text-sm text-gray-600">By Lead Type</p>
        </div>
        <div className="space-y-1">
          {Object.entries(lead_type_counts).map(([type, count]) => (
            <div key={type} className="flex justify-between text-sm">
              <span className={`badge ${
                type === 'AUCTION' ? 'badge-auction' :
                type === 'PREFORECLOSURE' ? 'badge-preforeclosure' :
                'badge-other'
              }`}>
                {type}
              </span>
              <span className="font-medium">{count.toLocaleString()}</span>
            </div>
          ))}
        </div>
      </div>

      {/* Score Stats */}
      <div className="card">
        <div className="flex items-center gap-3 mb-3">
          <div className="p-2 bg-green-100 rounded-lg">
            <DollarSign className="w-5 h-5 text-green-600" />
          </div>
          <p className="text-sm text-gray-600">Knock Score</p>
        </div>
        <div className="grid grid-cols-3 gap-2 text-center">
          <div>
            <p className="text-xs text-gray-500">Min</p>
            <p className="text-lg font-bold">{score_stats.min}</p>
          </div>
          <div>
            <p className="text-xs text-gray-500">Median</p>
            <p className="text-lg font-bold text-blue-600">{score_stats.median}</p>
          </div>
          <div>
            <p className="text-xs text-gray-500">Max</p>
            <p className="text-lg font-bold">{score_stats.max}</p>
          </div>
        </div>
      </div>

      {/* Top Territories */}
      <div className="card">
        <div className="flex items-center gap-3 mb-3">
          <div className="p-2 bg-purple-100 rounded-lg">
            <MapPin className="w-5 h-5 text-purple-600" />
          </div>
          <p className="text-sm text-gray-600">Top Territories</p>
        </div>
        <div className="space-y-1 max-h-[100px] overflow-y-auto">
          {sortedTerritories.slice(0, 5).map(([territory, count]) => (
            <div key={territory} className="flex justify-between text-sm">
              <span className="text-gray-700">
                {TERRITORY_NAMES[Number(territory)] || `Territory ${territory}`}
              </span>
              <span className="font-medium">{count}</span>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
