import { QuestionType, QUESTION_TYPE_LABELS } from '../../types';

const FILTER_COLORS: Record<string, string> = {
  all: 'bg-gray-100 text-gray-700 hover:bg-gray-200',
  choice: 'bg-blue-50 text-blue-700 hover:bg-blue-100 border-blue-200',
  fill_blank: 'bg-amber-50 text-amber-700 hover:bg-amber-100 border-amber-200',
  short_answer: 'bg-emerald-50 text-emerald-700 hover:bg-emerald-100 border-emerald-200',
  application: 'bg-rose-50 text-rose-700 hover:bg-rose-100 border-rose-200',
};

const FILTER_ACTIVE_COLORS: Record<string, string> = {
  all: 'bg-gray-700 text-white',
  choice: 'bg-blue-600 text-white border-blue-600',
  fill_blank: 'bg-amber-600 text-white border-amber-600',
  short_answer: 'bg-emerald-600 text-white border-emerald-600',
  application: 'bg-rose-600 text-white border-rose-600',
};

interface Props {
  selected: string;
  onSelect: (type: string) => void;
  counts?: Record<string, number>;
}

export function TypeFilter({ selected, onSelect, counts }: Props) {
  const types = ['all', 'choice', 'fill_blank', 'short_answer', 'application'] as const;

  return (
    <div className="flex flex-wrap gap-2">
      {types.map((t) => {
        const isActive = selected === t;
        const label = t === 'all' ? '全部' : QUESTION_TYPE_LABELS[t];
        const count = t === 'all' ? undefined : counts?.[t];
        const baseStyle = t === 'all' ? '' : 'border';

        return (
          <button
            key={t}
            onClick={() => onSelect(t)}
            className={`px-3.5 py-1.5 rounded-full text-sm font-medium transition-colors ${baseStyle} ${
              isActive ? FILTER_ACTIVE_COLORS[t] : FILTER_COLORS[t]
            }`}
          >
            {label}
            {count !== undefined && count > 0 && (
              <span className={`ml-1.5 ${isActive ? 'opacity-80' : 'opacity-50'}`}>({count})</span>
            )}
          </button>
        );
      })}
    </div>
  );
}
