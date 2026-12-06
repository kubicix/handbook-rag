import { AskResponse, ClauseView } from './models';

export function askResponse(overrides: Partial<AskResponse> = {}): AskResponse {
  return {
    kind: 'answer',
    answer_text: '',
    citations: [],
    clarification: null,
    passages: [],
    fallback: false,
    attempts: 1,
    timings_ms: {},
    trace_id: null,
    model: 'stub',
    prompt_version: 'p4',
    ...overrides,
  };
}

export function clauseView(overrides: Partial<ClauseView> = {}): ClauseView {
  return {
    clause_id: 'egitim/2025/limit',
    collection_id: 'ornek-sirket',
    doc_id: 'egitim/2025',
    doc_title: 'Eğitim',
    heading: 'Limit',
    text: '',
    lang: 'tr',
    version: null,
    valid_from: null,
    valid_to: null,
    translation_status: 'original',
    license: 'CC BY 4.0',
    source_path: 'tr/egitim.md',
    source_commit: null,
    source_url: null,
    document: [],
    original: null,
    ...overrides,
  };
}
