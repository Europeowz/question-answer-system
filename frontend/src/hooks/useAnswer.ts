import { useQuery } from '@tanstack/react-query';
import api from '../api/client';
import { Answer } from '../types';

export function useAnswer(questionId: string) {
  return useQuery<Answer>({
    queryKey: ['answer', questionId],
    queryFn: async () => {
      const { data } = await api.get<Answer>(`/questions/${questionId}/answer`);
      return data;
    },
    enabled: false, // Lazy: only fetch on reveal
    staleTime: Infinity, // Never refetch once loaded
  });
}
