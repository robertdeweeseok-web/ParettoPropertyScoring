'use client';

import { useState, useEffect } from 'react';
import { Settings, Save, X, ChevronDown, ChevronRight } from 'lucide-react';
import { getPreset, updatePreset, getDefaultConfig } from '@/lib/api';
import type { ScoringConfig } from '@/lib/types';

interface ConfigEditorProps {
  presetName: string;
  onSave?: () => void;
}

export default function ConfigEditor({ presetName, onSave }: ConfigEditorProps) {
  const [config, setConfig] = useState<ScoringConfig | null>(null);
  const [isOpen, setIsOpen] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [expandedSections, setExpandedSections] = useState<Set<string>>(new Set(['urgency']));

  useEffect(() => {
    loadConfig();
  }, [presetName]);

  const loadConfig = async () => {
    try {
      if (presetName === 'default') {
        const { config } = await getDefaultConfig();
        setConfig(config);
      } else {
        const preset = await getPreset(presetName);
        setConfig(preset.config);
      }
    } catch (err) {
      console.error('Failed to load config:', err);
    }
  };

  const toggleSection = (section: string) => {
    setExpandedSections((prev) => {
      const next = new Set(prev);
      if (next.has(section)) {
        next.delete(section);
      } else {
        next.add(section);
      }
      return next;
    });
  };

  const handleSave = async () => {
    if (!config || presetName === 'default') return;

    setIsSaving(true);
    try {
      await updatePreset(presetName, config);
      onSave?.();
      setIsOpen(false);
    } catch (err) {
      console.error('Failed to save config:', err);
    } finally {
      setIsSaving(false);
    }
  };

  const updateForeclosureTier = (index: number, field: 'max_days' | 'points', value: number) => {
    if (!config) return;
    const tiers = [...config.urgency_tiers.foreclosure];
    tiers[index] = { ...tiers[index], [field]: value };
    setConfig({
      ...config,
      urgency_tiers: { ...config.urgency_tiers, foreclosure: tiers },
    });
  };

  const updatePreforeclosureTier = (index: number, field: 'max_days' | 'points', value: number) => {
    if (!config) return;
    const tiers = [...config.urgency_tiers.preforeclosure];
    tiers[index] = { ...tiers[index], [field]: value };
    setConfig({
      ...config,
      urgency_tiers: { ...config.urgency_tiers, preforeclosure: tiers },
    });
  };

  const updateValueBand = (index: number, field: 'min' | 'max' | 'points', value: number) => {
    if (!config) return;
    const bands = [...config.value_bands];
    bands[index] = { ...bands[index], [field]: value };
    setConfig({ ...config, value_bands: bands });
  };

  const updatePenalty = (field: 'threshold' | 'points', value: number) => {
    if (!config) return;
    setConfig({
      ...config,
      penalty: { ...config.penalty, [field]: value },
    });
  };

  if (!isOpen) {
    return (
      <button
        onClick={() => setIsOpen(true)}
        className="btn btn-secondary flex items-center gap-2"
      >
        <Settings className="w-4 h-4" />
        Edit Config
      </button>
    );
  }

  if (!config) {
    return (
      <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50">
        <div className="bg-white rounded-xl p-8">
          <div className="animate-spin rounded-full h-8 w-8 border-b-2 border-blue-600" />
        </div>
      </div>
    );
  }

  return (
    <div className="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-xl max-w-3xl w-full max-h-[90vh] overflow-hidden flex flex-col">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b">
          <h2 className="text-lg font-semibold">
            Edit Configuration: {presetName}
          </h2>
          <button
            onClick={() => setIsOpen(false)}
            className="p-1 hover:bg-gray-100 rounded"
          >
            <X className="w-5 h-5" />
          </button>
        </div>

        {/* Content */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {/* Urgency Tiers - Foreclosure */}
          <div className="border rounded-lg">
            <button
              onClick={() => toggleSection('foreclosure')}
              className="w-full flex items-center justify-between p-3 hover:bg-gray-50"
            >
              <span className="font-medium">Foreclosure Urgency Tiers</span>
              {expandedSections.has('foreclosure') ? (
                <ChevronDown className="w-4 h-4" />
              ) : (
                <ChevronRight className="w-4 h-4" />
              )}
            </button>
            {expandedSections.has('foreclosure') && (
              <div className="p-3 pt-0 space-y-2">
                <p className="text-xs text-gray-500 mb-2">
                  Points based on days until auction
                </p>
                {config.urgency_tiers.foreclosure.map((tier, idx) => (
                  <div key={idx} className="flex items-center gap-2 text-sm">
                    <span className="w-20">≤</span>
                    <input
                      type="number"
                      value={tier.max_days === Infinity ? 999 : tier.max_days}
                      onChange={(e) =>
                        updateForeclosureTier(idx, 'max_days', Number(e.target.value))
                      }
                      className="input w-24"
                    />
                    <span>days →</span>
                    <input
                      type="number"
                      value={tier.points}
                      onChange={(e) =>
                        updateForeclosureTier(idx, 'points', Number(e.target.value))
                      }
                      className="input w-20"
                    />
                    <span>pts</span>
                  </div>
                ))}
                <div className="flex items-center gap-2 text-sm mt-2">
                  <span className="w-20">Past auction:</span>
                  <input
                    type="number"
                    value={config.urgency_tiers.foreclosure_past}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        urgency_tiers: {
                          ...config.urgency_tiers,
                          foreclosure_past: Number(e.target.value),
                        },
                      })
                    }
                    className="input w-20"
                  />
                  <span>pts</span>
                </div>
              </div>
            )}
          </div>

          {/* Urgency Tiers - Preforeclosure */}
          <div className="border rounded-lg">
            <button
              onClick={() => toggleSection('preforeclosure')}
              className="w-full flex items-center justify-between p-3 hover:bg-gray-50"
            >
              <span className="font-medium">Preforeclosure Freshness Tiers</span>
              {expandedSections.has('preforeclosure') ? (
                <ChevronDown className="w-4 h-4" />
              ) : (
                <ChevronRight className="w-4 h-4" />
              )}
            </button>
            {expandedSections.has('preforeclosure') && (
              <div className="p-3 pt-0 space-y-2">
                <p className="text-xs text-gray-500 mb-2">
                  Points based on days since preforeclosure (fresher = more points)
                </p>
                {config.urgency_tiers.preforeclosure.map((tier, idx) => (
                  <div key={idx} className="flex items-center gap-2 text-sm">
                    <span className="w-20">≤</span>
                    <input
                      type="number"
                      value={tier.max_days === Infinity ? 999 : tier.max_days}
                      onChange={(e) =>
                        updatePreforeclosureTier(idx, 'max_days', Number(e.target.value))
                      }
                      className="input w-24"
                    />
                    <span>days →</span>
                    <input
                      type="number"
                      value={tier.points}
                      onChange={(e) =>
                        updatePreforeclosureTier(idx, 'points', Number(e.target.value))
                      }
                      className="input w-20"
                    />
                    <span>pts</span>
                  </div>
                ))}
                <div className="flex items-center gap-2 text-sm mt-2">
                  <span className="w-20">No date:</span>
                  <input
                    type="number"
                    value={config.urgency_tiers.preforeclosure_no_date}
                    onChange={(e) =>
                      setConfig({
                        ...config,
                        urgency_tiers: {
                          ...config.urgency_tiers,
                          preforeclosure_no_date: Number(e.target.value),
                        },
                      })
                    }
                    className="input w-20"
                  />
                  <span>pts</span>
                </div>
              </div>
            )}
          </div>

          {/* Value Bands */}
          <div className="border rounded-lg">
            <button
              onClick={() => toggleSection('value')}
              className="w-full flex items-center justify-between p-3 hover:bg-gray-50"
            >
              <span className="font-medium">Value Bands</span>
              {expandedSections.has('value') ? (
                <ChevronDown className="w-4 h-4" />
              ) : (
                <ChevronRight className="w-4 h-4" />
              )}
            </button>
            {expandedSections.has('value') && (
              <div className="p-3 pt-0 space-y-2">
                {config.value_bands.map((band, idx) => (
                  <div key={idx} className="flex items-center gap-2 text-sm">
                    <span>$</span>
                    <input
                      type="number"
                      value={band.min}
                      onChange={(e) =>
                        updateValueBand(idx, 'min', Number(e.target.value))
                      }
                      className="input w-28"
                    />
                    <span>to $</span>
                    <input
                      type="number"
                      value={band.max}
                      onChange={(e) =>
                        updateValueBand(idx, 'max', Number(e.target.value))
                      }
                      className="input w-28"
                    />
                    <span>→</span>
                    <input
                      type="number"
                      value={band.points}
                      onChange={(e) =>
                        updateValueBand(idx, 'points', Number(e.target.value))
                      }
                      className="input w-20"
                    />
                    <span>pts</span>
                  </div>
                ))}
              </div>
            )}
          </div>

          {/* Penalty */}
          <div className="border rounded-lg">
            <button
              onClick={() => toggleSection('penalty')}
              className="w-full flex items-center justify-between p-3 hover:bg-gray-50"
            >
              <span className="font-medium">High Value Penalty</span>
              {expandedSections.has('penalty') ? (
                <ChevronDown className="w-4 h-4" />
              ) : (
                <ChevronRight className="w-4 h-4" />
              )}
            </button>
            {expandedSections.has('penalty') && (
              <div className="p-3 pt-0">
                <div className="flex items-center gap-2 text-sm">
                  <span>Value &gt; $</span>
                  <input
                    type="number"
                    value={config.penalty.threshold}
                    onChange={(e) =>
                      updatePenalty('threshold', Number(e.target.value))
                    }
                    className="input w-32"
                  />
                  <span>→</span>
                  <input
                    type="number"
                    value={config.penalty.points}
                    onChange={(e) =>
                      updatePenalty('points', Number(e.target.value))
                    }
                    className="input w-20"
                  />
                  <span>pts</span>
                </div>
              </div>
            )}
          </div>
        </div>

        {/* Footer */}
        <div className="flex items-center justify-end gap-3 p-4 border-t">
          <button
            onClick={() => setIsOpen(false)}
            className="btn btn-secondary"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            disabled={isSaving || presetName === 'default'}
            className="btn btn-primary flex items-center gap-2"
          >
            {isSaving ? (
              <>
                <div className="animate-spin rounded-full h-4 w-4 border-b-2 border-white" />
                Saving...
              </>
            ) : (
              <>
                <Save className="w-4 h-4" />
                Save Changes
              </>
            )}
          </button>
        </div>
        {presetName === 'default' && (
          <p className="text-xs text-gray-500 text-center pb-2">
            Create a new preset to customize the default configuration
          </p>
        )}
      </div>
    </div>
  );
}
