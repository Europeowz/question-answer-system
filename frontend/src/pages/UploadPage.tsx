import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { FileDropZone } from '../components/upload/FileDropZone';
import { useUpload } from '../hooks/useUpload';

export function UploadPage() {
  const { files, uploading, addFiles, removeFile, clearFiles, upload } = useUpload();
  const navigate = useNavigate();
  const [dragOverFile, setDragOverFile] = useState<number | null>(null);

  const handleUpload = async () => {
    const results = await upload();
    if (results.length > 0) {
      // Navigate to first document's questions page after a short delay for parsing
      setTimeout(() => {
        if (results.length === 1) {
          navigate(`/documents/${results[0].id}`);
        } else {
          navigate('/documents');
        }
      }, 1500);
    }
  };

  const formatSize = (bytes: number) => {
    if (bytes < 1024) return bytes + ' B';
    if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
    return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
  };

  const getFileIcon = (name: string) => {
    const ext = name.split('.').pop()?.toLowerCase();
    const colors: Record<string, string> = {
      doc: 'bg-blue-100 text-blue-600', docx: 'bg-blue-100 text-blue-600',
      pdf: 'bg-red-100 text-red-600',
      ppt: 'bg-orange-100 text-orange-600', pptx: 'bg-orange-100 text-orange-600',
    };
    return colors[ext || ''] || 'bg-gray-100 text-gray-600';
  };

  return (
    <div className="max-w-2xl mx-auto">
      <div className="mb-8">
        <h1 className="text-2xl font-bold text-gray-900">上传文件</h1>
        <p className="text-sm text-gray-500 mt-1">上传包含题目的文档，系统将自动解析和分类题目</p>
      </div>

      <FileDropZone onFilesSelected={addFiles} />

      {files.length > 0 && (
        <div className="mt-6 bg-white rounded-xl shadow-sm border border-gray-200 p-4">
          <h3 className="text-sm font-medium text-gray-700 mb-3">已选择的文件 ({files.length})</h3>
          <ul className="space-y-2">
            {files.map((file, i) => (
              <li
                key={file.name + file.size}
                className="flex items-center gap-3 px-3 py-2 rounded-lg bg-gray-50 hover:bg-gray-100 transition-colors"
              >
                <span className={`flex-shrink-0 w-8 h-8 rounded-lg flex items-center justify-center text-xs font-bold ${getFileIcon(file.name)}`}>
                  {file.name.split('.').pop()?.toUpperCase()}
                </span>
                <div className="flex-1 min-w-0">
                  <p className="text-sm text-gray-700 truncate">{file.name}</p>
                  <p className="text-xs text-gray-400">{formatSize(file.size)}</p>
                </div>
                <button
                  onClick={() => removeFile(i)}
                  className="p-1 text-gray-400 hover:text-red-500 transition-colors"
                  disabled={uploading}
                >
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </li>
            ))}
          </ul>

          <div className="flex gap-3 mt-4">
            <button
              onClick={handleUpload}
              disabled={uploading}
              className="flex-1 py-2.5 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
            >
              {uploading ? '正在上传并解析...' : '开始上传并解析'}
            </button>
            <button
              onClick={clearFiles}
              disabled={uploading}
              className="px-4 py-2.5 border border-gray-300 text-gray-600 rounded-lg text-sm font-medium hover:bg-gray-50 disabled:opacity-50 transition-colors"
            >
              清空
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
