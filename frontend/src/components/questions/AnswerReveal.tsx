import { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { Answer, AnswerSource } from '../../types';
import { useAnswer } from '../../hooks/useAnswer';
import api from '../../api/client';
import { LoadingSpinner } from '../common/LoadingSpinner';

const SOURCE_LABELS: Record<AnswerSource, string> = {
  extracted: '原文提取',
  ai_generated: 'AI 生成',
};

const SOURCE_STYLES: Record<AnswerSource, string> = {
  extracted: 'bg-green-100 text-green-700',
  ai_generated: 'bg-purple-100 text-purple-700',
};

interface ImageList {
  document_id: string;
  count: number;
  urls: string[];
}

function DocumentImages({ documentId, imageIndexes }: { documentId: string; imageIndexes?: string | null }) {
  const hasIndexes = !!(imageIndexes && imageIndexes !== '[]' && imageIndexes !== 'null');
  const { data } = useQuery<ImageList>({
    queryKey: ['images', documentId, imageIndexes],
    queryFn: async () => {
      const params: Record<string, string | number> = {};
      if (imageIndexes) params.indexes = imageIndexes;
      const { data } = await api.get<ImageList>(`/documents/${documentId}/images`, { params });
      return data;
    },
    enabled: !!documentId && hasIndexes,
  });

  if (!data || data.count === 0) return null;

  return (
    <div className="space-y-3">
      <p className="text-sm font-medium text-gray-500">文档图片</p>
      {data.urls.map((url, i) => (
        <a key={i} href={url} target="_blank" rel="noopener noreferrer">
          <img
            src={url}
            alt={`文档图片 ${i + 1}`}
            className="max-w-full rounded-lg border border-gray-200 hover:shadow-md transition-shadow cursor-pointer"
            style={{ maxHeight: 400 }}
          />
        </a>
      ))}
    </div>
  );
}

function AnswerPanel({ answer, documentId, imageIndexes }: { answer: Answer; documentId?: string; imageIndexes?: string | null }) {
  return (
    <div className="mt-4 border-t border-gray-100 pt-4 space-y-3 animate-fadeIn">
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium text-gray-500">答案</span>
        <span className={`text-xs px-2 py-0.5 rounded-full ${SOURCE_STYLES[answer.source]}`}>
          {SOURCE_LABELS[answer.source]}
        </span>
      </div>
      <div className="p-4 bg-indigo-50 rounded-lg border border-indigo-100">
        <p className="text-sm text-gray-800 whitespace-pre-wrap">{answer.content}</p>
      </div>
      {answer.explanation && (
        <>
          <p className="text-sm font-medium text-gray-500 mt-3">解析</p>
          <div className="p-4 bg-amber-50 rounded-lg border border-amber-100">
            <p className="text-sm text-gray-700 whitespace-pre-wrap leading-relaxed">{answer.explanation}</p>
          </div>
        </>
      )}
      {documentId && <DocumentImages documentId={documentId} imageIndexes={imageIndexes} />}
    </div>
  );
}

export function AnswerReveal({ questionId, documentId, imageIndexes }: { questionId: string; documentId?: string; imageIndexes?: string | null }) {
  const [revealed, setRevealed] = useState(false);
  const { data: answer, isLoading, isError, error, refetch } = useAnswer(questionId);

  const handleReveal = () => {
    setRevealed(true);
    if (!answer) {
      refetch();
    }
  };

  if (!revealed) {
    return (
      <div className="mt-3">
        <button
          onClick={handleReveal}
          className="inline-flex items-center gap-1.5 px-4 py-2 text-sm font-medium text-indigo-600 bg-indigo-50 border border-indigo-200 rounded-lg hover:bg-indigo-100 transition-colors"
        >
          <svg className="w-4 h-4" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
          </svg>
          查看解析
        </button>
      </div>
    );
  }

  if (isLoading) {
    return (
      <div className="mt-4">
        <LoadingSpinner text="正在获取答案解析..." />
      </div>
    );
  }

  if (isError) {
    return (
      <div className="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg">
        <p className="text-sm text-red-600">获取答案失败: {(error as Error)?.message || '未知错误'}</p>
        <button
          onClick={() => refetch()}
          className="mt-2 text-sm text-red-600 underline hover:no-underline"
        >
          重试
        </button>
      </div>
    );
  }

  if (!answer) return null;

  return <AnswerPanel answer={answer} documentId={documentId} imageIndexes={imageIndexes} />;
}
