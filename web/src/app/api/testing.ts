import { Observable, Subject } from 'rxjs';
import { AskRequest, AskResponse, ClauseView, CollectionInfo, CompareRequest, CompareResponse, Hit } from './models';

export function askResponse(overrides: Partial<AskResponse> = {}): AskResponse {
  return {
    kind: 'answer',
    answer_text: '',
    answer_lang: 'tr',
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

export function hit(overrides: Partial<Hit> = {}): Hit {
  return {
    rank: 1,
    passage_id: 'p1',
    clause_ids: ['egitim/2025/limit'],
    score: 1,
    doc_id: 'egitim/2025',
    doc_title: 'Eğitim',
    heading: 'Limit',
    text: '',
    version: null,
    valid_from: null,
    valid_to: null,
    validity_basis: null,
    basis_question: null,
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

export function collections(): CollectionInfo[] {
  return [
    {
      id: 'clef',
      name: 'Clef',
      kind: 'archive',
      license: 'CC0',
      languages: ['tr', 'en'],
      sample_questions: [
        'Bugün kaç gün iznim kaldı?',
        'İzinler nasıl birikiyor?',
        'Yan haklar nelerdir?',
        'Performans değerlendirmesi nasıl yapılır?',
      ],
    },
    {
      id: 'ornek-sirket',
      name: 'Örnek Şirket',
      kind: 'fictional',
      license: 'CC BY 4.0',
      languages: ['tr'],
      sample_questions: [
        'Promosyon ne zaman?',
        'Maaş bordromu nereden indirebilirim?',
        'Eğitim bütçesi ne kadar?',
        'Uzaktan çalışma kuralları nelerdir?',
      ],
    },
  ];
}

export function clarifyResponse(overrides: Partial<AskResponse> = {}): AskResponse {
  return askResponse({
    kind: 'clarify',
    clarification: {
      question: 'Which one do you mean?',
      expects: 'option',
      options: [
        { label: 'Terfi', clause_ids: ['kariyer/terfi'] },
        { label: 'Banka promosyonu', clause_ids: ['yan-hak/banka-promosyonu'] },
      ],
    },
    ...overrides,
  });
}

export function dateClarifyResponse(overrides: Partial<AskResponse> = {}): AskResponse {
  return askResponse({
    kind: 'clarify',
    clarification: { question: 'As of which date?', expects: 'date' },
    ...overrides,
  });
}

// Stand-in for HandbookApi with controllable subjects; ask calls are recorded.
export class FakeHandbookApi {
  // A fresh subject per collections() call, so a retry can succeed after a failure.
  collections$ = new Subject<CollectionInfo[]>();
  collectionsCalls = 0;
  readonly ask$ = new Subject<AskResponse>();
  readonly askCalls: AskRequest[] = [];

  collections(): Observable<CollectionInfo[]> {
    this.collectionsCalls++;
    this.collections$ = new Subject<CollectionInfo[]>();
    return this.collections$;
  }

  ask(req: AskRequest): Observable<AskResponse> {
    this.askCalls.push(req);
    return this.ask$;
  }

  // One subject per compare() call, in call order.
  readonly compareCalls: CompareRequest[] = [];
  readonly compareSubjects: Subject<CompareResponse>[] = [];

  compare(req: CompareRequest): Observable<CompareResponse> {
    this.compareCalls.push(req);
    const subject = new Subject<CompareResponse>();
    this.compareSubjects.push(subject);
    return subject;
  }

  // One subject per clause() call, in call order.
  readonly clauseCalls: { collectionId: string; clauseId: string; lang?: 'tr' | 'en' }[] = [];
  readonly clauseSubjects: Subject<ClauseView>[] = [];

  clause(collectionId: string, clauseId: string, lang?: 'tr' | 'en'): Observable<ClauseView> {
    this.clauseCalls.push({ collectionId, clauseId, lang });
    const subject = new Subject<ClauseView>();
    this.clauseSubjects.push(subject);
    return subject;
  }
}
