import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query';
import toast from 'react-hot-toast';
import api from '../api/client';
import { DocumentListOut } from '../types';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorBanner } from '../components/common/ErrorBanner';
import { EmptyState } from '../components/common/EmptyState';

const STATUS_LABELS: Record<string, string> = {
  uploaded: '等待解析',
  parsing: '解析中',
  completed: '已完成',
  failed: '解析失败',
};

const STATUS_STYLES: Record<string, string> = {
  uploaded: 'bg-gray-100 text-gray-600',
  parsing: 'bg-blue-100 text-blue-600',
  completed: 'bg-green-100 text-green-600',
  failed: 'bg-red-100 text-red-600',
};

const FILE_ICON_COLORS: Record<string, string> = {
  doc: 'bg-blue-100 text-blue-600', docx: 'bg-blue-100 text-blue-600',
  pdf: 'bg-red-100 text-red-600',
  ppt: 'bg-orange-100 text-orange-600', pptx: 'bg-orange-100 text-orange-600',
};

function formatSize(bytes: number) {
  if (bytes < 1024) return bytes + ' B';
  if (bytes < 1024 * 1024) return (bytes / 1024).toFixed(1) + ' KB';
  return (bytes / (1024 * 1024)).toFixed(1) + ' MB';
}

function formatDate(dateStr: string) {
  return new Date(dateStr).toLocaleString('zh-CN');
}

function ConfirmDialog({ title, message, onConfirm, onCancel }: {
  title: string; message: string; onConfirm: () => void; onCancel: () => void;
}) {
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center">
      <div className="absolute inset-0 bg-black/40" onClick={onCancel} />
      <div className="relative bg-white rounded-xl shadow-xl p-6 w-full max-w-sm mx-4">
        <h3 className="text-lg font-semibold text-gray-900 mb-2">{title}</h3>
        <p className="text-sm text-gray-500 mb-5">{message}</p>
        <div className="flex gap-3 justify-end">
          <button onClick={onCancel} className="px-4 py-2 border border-gray-300 text-gray-600 rounded-lg text-sm hover:bg-gray-50 transition-colors">
            取消
          </button>
          <button onClick={onConfirm} className="px-4 py-2 bg-red-600 text-white rounded-lg text-sm font-medium hover:bg-red-700 transition-colors">
            删除
          </button>
        </div>
      </div>
    </div>
  );
}

export function DocumentsPage() {
  const queryClient = useQueryClient();
  const [deleteTarget, setDeleteTarget] = useState<string | null>(null);

  const { data, isLoading, error } = useQuery<DocumentListOut>({
    queryKey: ['documents'],
    queryFn: async () => {
      const { data } = await api.get<DocumentListOut>('/documents');
      return data;
    },
    refetchInterval: (query) => {
      const docs = query.state.data?.data;
      if (docs?.some(d => d.status === 'uploaded' || d.status === 'parsing')) {
        return 2000;
      }
      return false;
    },
  });

  const deleteMutation = useMutation({
    mutationFn: (docId: string) => api.delete(`/documents/${docId}`),
    onSuccess: () => {
      queryClient.invalidateQueries({ queryKey: ['documents'] });
      toast.success('文档已删除');
      setDeleteTarget(null);
    },
    onError: (err: any) => {
      toast.error(err?.response?.data?.detail || '删除失败');
      setDeleteTarget(null);
    },
  });

  if (isLoading) return <LoadingSpinner text="加载文档列表..." />;
  if (error) return <ErrorBanner message={`加载失败: ${(error as Error).message}`} />;

  const documents = data?.data || [];

  if (documents.length === 0) {
    return (
      <EmptyState
        title="还没有导入文件"
        description="上传包含题目的 doc、docx、ppt 或 pdf 文件开始使用"
        actionLabel="去上传文件"
        actionTo="/upload"
      />
    );
  }

  const targetDoc = deleteTarget ? documents.find(d => d.id === deleteTarget) : null;

  return (
    <div>
      <div className="flex items-center justify-between mb-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">文档列表</h1>
          <p className="text-sm text-gray-500 mt-1">共 {data?.total || 0} 个文档</p>
        </div>
        <Link
          to="/upload"
          className="px-4 py-2 bg-indigo-600 text-white rounded-lg text-sm font-medium hover:bg-indigo-700 transition-colors"
        >
          上传文件
        </Link>
      </div>

      <div className="grid gap-4">
        {documents.map((doc) => (
          <div
            key={doc.id}
            className={`relative group bg-white rounded-xl shadow-sm border border-gray-200 p-5 transition-all ${
              doc.status === 'completed'
                ? 'hover:shadow-md hover:border-indigo-200'
                : 'opacity-75'
            }`}
          >
            <div className="flex items-center gap-4">
              <Link
                to={doc.status === 'completed' ? `/documents/${doc.id}` : '#'}
                className="flex items-center gap-4 flex-1 min-w-0"
                onClick={(e) => { if (doc.status !== 'completed') e.preventDefault(); }}
              >
                <div className={`flex-shrink-0 w-10 h-10 rounded-xl flex items-center justify-center text-xs font-bold ${FILE_ICON_COLORS[doc.file_type] || 'bg-gray-100 text-gray-600'}`}>
                  {doc.file_type.toUpperCase()}
                </div>
                <div className="flex-1 min-w-0">
                  <h3 className="text-sm font-medium text-gray-900 truncate">{doc.original_name}</h3>
                  <p className="text-xs text-gray-400 mt-0.5">
                    {formatSize(doc.file_size)} · {formatDate(doc.created_at)}
                  </p>
                </div>
              </Link>
              <div className="flex items-center gap-3">
                {doc.status === 'completed' && (
                  <span className="text-sm text-gray-500">
                    {doc.question_count} 道题
                  </span>
                )}
                {(doc.status === 'parsing' || doc.status === 'uploaded') && (
                  <div className="flex items-center gap-2 min-w-[180px]">
                    <div className="flex-1 h-2 bg-gray-200 rounded-full overflow-hidden">
                      <div
                        className="h-full bg-indigo-500 rounded-full transition-all duration-500"
                        style={{ width: `${Math.max(doc.progress || 0, 5)}%` }}
                      />
                    </div>
                    <span className="text-xs text-gray-400 whitespace-nowrap">{doc.progress || 0}%</span>
                  </div>
                )}
                <span className={`inline-block px-2.5 py-1 rounded-full text-xs font-medium ${STATUS_STYLES[doc.status]}`}>
                  {doc.progress_message || STATUS_LABELS[doc.status]}
                </span>
                <button
                  onClick={(e) => { e.preventDefault(); setDeleteTarget(doc.id); }}
                  className="p-2 rounded-lg text-gray-300 hover:text-red-500 hover:bg-red-50 md:opacity-0 md:group-hover:opacity-100 transition-all"
                  title="删除文档"
                >
                  <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2}
                      d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
                  </svg>
                </button>
              </div>
            </div>
            {doc.status === 'failed' && doc.error_message && (
              <div className="mt-3 p-2 bg-red-50 rounded-lg">
                <p className="text-xs text-red-600">{doc.error_message}</p>
              </div>
            )}
          </div>
        ))}
      </div>

      {deleteTarget && targetDoc && (
        <ConfirmDialog
          title="删除文档"
          message={`确定要删除「${targetDoc.original_name}」吗？该文档下的 ${targetDoc.question_count} 道题目也将被删除，此操作不可撤销。`}
          onConfirm={() => deleteMutation.mutate(deleteTarget)}
          onCancel={() => setDeleteTarget(null)}
        />
      )}
    </div>
  );
}
