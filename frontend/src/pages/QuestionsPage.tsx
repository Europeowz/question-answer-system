import { useState, useMemo } from 'react';
import { useParams, Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import api from '../api/client';
import { Document, QuestionType } from '../types';
import { useQuestions } from '../hooks/useQuestions';
import { QuestionCard } from '../components/questions/QuestionCard';
import { TypeFilter } from '../components/questions/TypeFilter';
import { LoadingSpinner } from '../components/common/LoadingSpinner';
import { ErrorBanner } from '../components/common/ErrorBanner';
import { EmptyState } from '../components/common/EmptyState';

export function QuestionsPage() {
  const { id } = useParams<{ id: string }>();
  const [typeFilter, setTypeFilter] = useState('all');

  const { data: doc } = useQuery<Document>({
    queryKey: ['document', id],
    queryFn: async () => {
      const { data } = await api.get<Document>(`/documents/${id}`);
      return data;
    },
    enabled: !!id,
    refetchInterval: (query) => {
      const doc = query.state.data;
      if (doc && (doc.status === 'uploaded' || doc.status === 'parsing')) {
        return 1500;
      }
      return false;
    },
  });

  const { data: questionsData, isLoading, error } = useQuestions(id || '', typeFilter);

  const typeCounts = useMemo(() => {
    const counts: Record<string, number> = {};
    if (questionsData?.data) {
      questionsData.data.forEach(q => {
        counts[q.question_type] = (counts[q.question_type] || 0) + 1;
      });
    }
    return counts;
  }, [questionsData]);

  if (!id) return <ErrorBanner message="缺少文档 ID" />;

  if (doc?.status === 'uploaded' || doc?.status === 'parsing') {
    const pct = doc.progress || 0;
    return (
      <div className="max-w-lg mx-auto py-16">
        <p className="text-center text-base font-medium text-gray-700 mb-4">
          {doc.progress_message || (doc.status === 'uploaded' ? '等待解析开始...' : '正在解析文件...')}
        </p>
        <div className="h-3 bg-gray-200 rounded-full overflow-hidden mb-3">
          <div
            className="h-full bg-gradient-to-r from-indigo-500 to-purple-500 rounded-full transition-all duration-700 ease-out"
            style={{ width: `${Math.max(pct, 2)}%` }}
          />
        </div>
        <div className="flex justify-between text-xs text-gray-400">
          <span>{pct}%</span>
          <span>{pct < 25 ? '提取文本' : pct < 50 ? 'AI 分析中' : pct < 90 ? '处理结果' : '即将完成'}</span>
        </div>
        <div className="mt-6 flex justify-center">
          <div className="w-6 h-6 border-3 border-indigo-200 border-t-indigo-600 rounded-full animate-spin" />
        </div>
      </div>
    );
  }

  if (doc?.status === 'failed') {
    return (
      <div className="max-w-2xl mx-auto">
        <ErrorBanner message={`文件解析失败: ${doc.error_message || '未知错误'}`} />
        <div className="text-center mt-4">
          <Link to="/documents" className="text-sm text-indigo-600 hover:underline">返回文档列表</Link>
        </div>
      </div>
    );
  }

  return (
    <div>
      <div className="flex items-center gap-4 mb-6">
        <Link
          to="/documents"
          className="flex-shrink-0 p-2 rounded-lg hover:bg-gray-100 transition-colors text-gray-500"
        >
          <svg className="w-5 h-5" fill="none" viewBox="0 0 24 24" stroke="currentColor">
            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 19l-7-7 7-7" />
          </svg>
        </Link>
        <div className="flex-1 min-w-0">
          <h1 className="text-2xl font-bold text-gray-900 truncate">
            {doc?.original_name || '题目列表'}
          </h1>
          <p className="text-sm text-gray-500 mt-0.5">
            共 {questionsData?.total || 0} 道题
          </p>
        </div>
      </div>

      <div className="mb-6">
        <TypeFilter selected={typeFilter} onSelect={setTypeFilter} counts={typeCounts} />
      </div>

      {isLoading ? (
        <LoadingSpinner />
      ) : error ? (
        <ErrorBanner message={`加载题目失败: ${(error as Error).message}`} />
      ) : !questionsData?.data?.length ? (
        <EmptyState
          title="该分类下没有题目"
          description="尝试选择其他分类"
        />
      ) : (
        <div className="space-y-4">
          {questionsData.data.map((q, i) => (
            <QuestionCard key={q.id} question={q} index={i} />
          ))}
        </div>
      )}
    </div>
  );
}
