export type QuestionType = 'choice' | 'fill_blank' | 'short_answer' | 'application';
export type DocumentStatus = 'uploaded' | 'parsing' | 'completed' | 'failed';
export type AnswerSource = 'extracted' | 'ai_generated';

export interface Option {
  label: string;
  text: string;
}

export interface Document {
  id: string;
  original_name: string;
  file_type: string;
  file_size: number;
  status: DocumentStatus;
  progress: number;
  progress_message?: string | null;
  question_count: number;
  error_message?: string | null;
  created_at: string;
}

export interface DocumentListOut {
  data: Document[];
  total: number;
}

export interface QuestionDetail {
  id: string;
  document_id: string;
  question_type: QuestionType;
  question_text: string;
  options: Option[] | null;
  page: number | null;
  image_indexes: string | null;  // JSON array like "[0, 2]"
  order_index: number;
  created_at: string;
}

export interface QuestionListOut {
  data: QuestionDetail[];
  total: number;
}

export interface Answer {
  id: string;
  question_id: string;
  source: AnswerSource;
  content: string;
  explanation: string | null;
  created_at: string;
}

export const QUESTION_TYPE_LABELS: Record<QuestionType, string> = {
  choice: '选择题',
  fill_blank: '填空题',
  short_answer: '简答题',
  application: '应用题',
};

export const QUESTION_TYPE_COLORS: Record<QuestionType, string> = {
  choice: 'bg-blue-100 text-blue-800 border-blue-200',
  fill_blank: 'bg-amber-100 text-amber-800 border-amber-200',
  short_answer: 'bg-emerald-100 text-emerald-800 border-emerald-200',
  application: 'bg-rose-100 text-rose-800 border-rose-200',
};
