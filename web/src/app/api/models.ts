// Mirrors the API's pydantic models (snake_case field names, dates as ISO strings).

export type Kind = 'answer' | 'clarify' | 'personal_record' | 'no_basis';

export interface Hit {
  rank: number;
  passage_id: string;
  clause_ids: string[];
  score: number;
  doc_id: string;
  doc_title: string;
  heading: string;
  text: string;
  version: string | null;
  valid_from: string | null;
  valid_to: string | null;
  validity_basis: string | null;
  basis_question: string | null;
}

export interface ClarifyOption {
  label: string;
  clause_ids: string[];
}

export interface Clarification {
  clause_ids?: string[] | null;
  date?: string | null;
}

export interface AskRequest {
  collection_id: string;
  question: string;
  clarification?: Clarification | null;
}

export interface Citation {
  clause_id: string;
  doc_title: string;
  heading: string;
  version: string | null;
}

export interface ClarificationPrompt {
  question: string;
  expects: 'option' | 'date';
  options?: ClarifyOption[];
}

export interface AskResponse {
  kind: Kind;
  answer_text: string;
  answer_lang: 'tr' | 'en';
  citations: Citation[];
  clarification: ClarificationPrompt | null;
  passages: Hit[];
  fallback: boolean;
  attempts: number;
  timings_ms: Record<string, number>;
  trace_id: string | null;
  model: string;
  prompt_version: string;
}

export interface CollectionInfo {
  id: string;
  name: string;
  kind: 'archive' | 'fictional';
  license: string;
  languages: string[];
  sample_questions: string[];
}

export interface CompareRequest {
  collection_id: string;
  question: string;
  top_n?: number;
  as_of?: string | null;
}

export interface CompareResponse {
  bm25: Hit[];
  dense: Hit[];
  hybrid: Hit[];
  timings_ms: Record<string, number>;
}

export interface ClauseInDoc {
  clause_id: string;
  heading: string;
  text: string;
}

export interface OriginalText {
  lang: 'tr' | 'en';
  heading: string;
  text: string;
}

export interface ClauseView {
  clause_id: string;
  collection_id: string;
  doc_id: string;
  doc_title: string;
  heading: string;
  text: string;
  lang: 'tr' | 'en';
  version: string | null;
  valid_from: string | null;
  valid_to: string | null;
  translation_status: 'original' | 'reviewed' | 'machine';
  license: string;
  source_path: string;
  source_commit: string | null;
  source_url: string | null;
  document: ClauseInDoc[];
  original: OriginalText | null;
}

export interface ApiError {
  status: number;
  code: string;
  detail: string;
  retryAfter: number | null;
}
