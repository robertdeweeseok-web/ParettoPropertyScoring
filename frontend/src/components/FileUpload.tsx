'use client';

import { useCallback, useState } from 'react';
import { useDropzone } from 'react-dropzone';
import { Upload, FileText, AlertCircle } from 'lucide-react';

interface FileUploadProps {
  onUpload: (file: File) => void;
  isLoading: boolean;
  error: string | null;
}

export default function FileUpload({ onUpload, isLoading, error }: FileUploadProps) {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);

  const onDrop = useCallback((acceptedFiles: File[]) => {
    if (acceptedFiles.length > 0) {
      const file = acceptedFiles[0];
      setSelectedFile(file);
      onUpload(file);
    }
  }, [onUpload]);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: {
      'text/csv': ['.csv'],
    },
    maxFiles: 1,
    disabled: isLoading,
  });

  return (
    <div className="card">
      <h2 className="text-xl font-semibold mb-4">Upload Property Leads</h2>

      <div
        {...getRootProps()}
        className={`
          border-2 border-dashed rounded-xl p-12 text-center cursor-pointer
          transition-colors
          ${isDragActive ? 'border-blue-500 bg-blue-50' : 'border-gray-300 hover:border-gray-400'}
          ${isLoading ? 'opacity-50 cursor-not-allowed' : ''}
        `}
      >
        <input {...getInputProps()} />

        {isLoading ? (
          <div className="flex flex-col items-center">
            <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600 mb-4" />
            <p className="text-gray-600">Processing file...</p>
          </div>
        ) : selectedFile ? (
          <div className="flex flex-col items-center">
            <FileText className="w-12 h-12 text-green-600 mb-4" />
            <p className="text-gray-800 font-medium">{selectedFile.name}</p>
            <p className="text-gray-500 text-sm mt-1">
              {(selectedFile.size / 1024).toFixed(1)} KB
            </p>
            <p className="text-blue-600 text-sm mt-3">
              Drop another file to replace
            </p>
          </div>
        ) : (
          <div className="flex flex-col items-center">
            <Upload className="w-12 h-12 text-gray-400 mb-4" />
            <p className="text-gray-600 mb-2">
              {isDragActive
                ? 'Drop the CSV file here'
                : 'Drag and drop a CSV file here, or click to select'}
            </p>
            <p className="text-gray-400 text-sm">
              Supported format: CSV (max 10 MB)
            </p>
          </div>
        )}
      </div>

      {error && (
        <div className="mt-4 p-4 bg-red-50 border border-red-200 rounded-lg flex items-start gap-3">
          <AlertCircle className="w-5 h-5 text-red-600 flex-shrink-0 mt-0.5" />
          <div>
            <p className="text-red-800 font-medium">Upload Error</p>
            <p className="text-red-600 text-sm">{error}</p>
          </div>
        </div>
      )}

      <div className="mt-6 p-4 bg-gray-50 rounded-lg">
        <h3 className="font-medium text-gray-800 mb-2">Expected CSV Format</h3>
        <p className="text-gray-600 text-sm mb-2">
          Your CSV should include columns for property information. Column names can vary -
          the tool will help you map them to the required fields:
        </p>
        <ul className="text-sm text-gray-600 space-y-1">
          <li><span className="font-medium">Required:</span> Owner Name, Address, City</li>
          <li><span className="font-medium">Optional:</span> Value/ARV, Ownership Years, Auction Date, Preforeclosure Date</li>
        </ul>
      </div>
    </div>
  );
}
