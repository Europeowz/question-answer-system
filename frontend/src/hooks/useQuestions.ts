import { useQuery } from '@tanstack/react-query';
import api from '../api/client';
import { QuestionListOut } from '../types';

export function useQuestions(documentId: string, type: string) {
  return useQuery<QuestionListOut>({
    queryKey: ['questions', documentId, type],
    queryFn: async () => {
      const params: Record<string, string | number> = { document_id: documentId, per_page: 200 };
      if (type && type !== 'all') {
        params.type = type;
      }
      const { data } = await api.get<QuestionListOut>('/questions', { params });
      return data;
    },
    enabled: !!documentId,
  });
}
