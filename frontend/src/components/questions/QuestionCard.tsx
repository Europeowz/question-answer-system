import { QuestionDetail } from '../../types';
import { QuestionTypeBadge } from './QuestionTypeBadge';
import { OptionsList } from './OptionsList';
import { AnswerReveal } from './AnswerReveal';

export function QuestionCard({ question, index }: { question: QuestionDetail; index: number }) {
  // Remove option lines from question text for cleaner display (options shown in OptionsList)
  const displayText = question.question_type === 'choice' && question.options
    ? question.question_text.replace(/[A-D]\s*[.、]\s*.+/g, '').trim()
    : question.question_text;

  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-200 p-6 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between gap-4 mb-3">
        <div className="flex items-center gap-3 min-w-0">
          <span className="flex-shrink-0 w-8 h-8 rounded-lg bg-gray-100 flex items-center justify-center text-sm font-semibold text-gray-500">
            {index + 1}
          </span>
          <QuestionTypeBadge type={question.question_type} />
        </div>
      </div>

      <p className="text-base text-gray-800 leading-relaxed whitespace-pre-wrap">{displayText}</p>

      {question.options && question.options.length > 0 && (
        <OptionsList options={question.options} />
      )}

      <AnswerReveal questionId={question.id} documentId={question.document_id} imageIndexes={question.image_indexes} />
    </div>
  );
}
