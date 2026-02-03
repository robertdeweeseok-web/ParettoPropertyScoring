'use client';

import { useState, useEffect } from 'react';
import { Settings, Save, Trash2, Plus } from 'lucide-react';
import { getPresets, createPreset, deletePreset, getDefaultConfig } from '@/lib/api';
import type { Preset, ScoringConfig } from '@/lib/types';

interface PresetManagerProps {
  selectedPreset: string;
  onPresetChange: (presetName: string) => void;
}

export default function PresetManager({
  selectedPreset,
  onPresetChange,
}: PresetManagerProps) {
  const [presets, setPresets] = useState<Preset[]>([]);
  const [isOpen, setIsOpen] = useState(false);
  const [newPresetName, setNewPresetName] = useState('');
  const [isCreating, setIsCreating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    loadPresets();
  }, []);

  const loadPresets = async () => {
    try {
      const data = await getPresets();
      setPresets(data);
    } catch (err) {
      console.error('Failed to load presets:', err);
    }
  };

  const handleCreate = async () => {
    if (!newPresetName.trim()) return;

    setIsCreating(true);
    setError(null);

    try {
      // Get default config as base
      const { config } = await getDefaultConfig();
      await createPreset(newPresetName.trim(), config);
      await loadPresets();
      setNewPresetName('');
      onPresetChange(newPresetName.trim());
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : 'Failed to create preset';
      setError(message);
    } finally {
      setIsCreating(false);
    }
  };

  const handleDelete = async (name: string) => {
    if (name === 'default') return;
    if (!confirm(`Delete preset "${name}"?`)) return;

    try {
      await deletePreset(name);
      await loadPresets();
      if (selectedPreset === name) {
        onPresetChange('default');
      }
    } catch (err) {
      console.error('Failed to delete preset:', err);
    }
  };

  return (
    <div className="relative">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="btn btn-secondary flex items-center gap-2"
      >
        <Settings className="w-4 h-4" />
        Preset: {selectedPreset}
      </button>

      {isOpen && (
        <div className="absolute top-full right-0 mt-2 w-72 bg-white rounded-lg shadow-lg border z-50">
          <div className="p-3 border-b">
            <h3 className="font-medium">Scoring Presets</h3>
            <p className="text-xs text-gray-500 mt-1">
              Presets store all scoring configuration
            </p>
          </div>

          <div className="max-h-60 overflow-y-auto">
            {presets.map((preset) => (
              <div
                key={preset.id}
                className={`flex items-center justify-between px-3 py-2 hover:bg-gray-50 ${
                  selectedPreset === preset.name ? 'bg-blue-50' : ''
                }`}
              >
                <button
                  onClick={() => {
                    onPresetChange(preset.name);
                    setIsOpen(false);
                  }}
                  className="flex-1 text-left text-sm"
                >
                  {preset.name}
                  {preset.name === 'default' && (
                    <span className="text-xs text-gray-400 ml-1">(base)</span>
                  )}
                </button>
                {preset.name !== 'default' && (
                  <button
                    onClick={() => handleDelete(preset.name)}
                    className="p-1 text-gray-400 hover:text-red-600"
                  >
                    <Trash2 className="w-4 h-4" />
                  </button>
                )}
              </div>
            ))}
          </div>

          <div className="p-3 border-t">
            <div className="flex gap-2">
              <input
                type="text"
                value={newPresetName}
                onChange={(e) => setNewPresetName(e.target.value)}
                placeholder="New preset name"
                className="input text-sm flex-1"
              />
              <button
                onClick={handleCreate}
                disabled={!newPresetName.trim() || isCreating}
                className="btn btn-primary p-2"
              >
                <Plus className="w-4 h-4" />
              </button>
            </div>
            {error && (
              <p className="text-xs text-red-600 mt-1">{error}</p>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
