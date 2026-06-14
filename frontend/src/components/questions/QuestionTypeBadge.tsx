import { QuestionType, QUESTION_TYPE_LABELS, QUESTION_TYPE_COLORS } from '../../types';

export function QuestionTypeBadge({ type }: { type: QuestionType }) {
  return (
    <span className={`inline-block px-2.5 py-0.5 rounded-full text-xs font-medium border ${QUESTION_TYPE_COLORS[type]}`}>
      {QUESTION_TYPE_LABELS[type]}
    </span>
  );
}
