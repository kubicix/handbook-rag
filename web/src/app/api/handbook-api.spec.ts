import { TestBed } from '@angular/core/testing';
import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { HandbookApi } from './handbook-api';
import { ApiError, AskResponse } from './models';
import { askResponse, clauseView } from './testing';

describe('HandbookApi', () => {
  let api: HandbookApi;
  let http: HttpTestingController;

  beforeEach(() => {
    TestBed.configureTestingModule({
      providers: [provideHttpClient(), provideHttpClientTesting()],
    });
    api = TestBed.inject(HandbookApi);
    http = TestBed.inject(HttpTestingController);
  });

  afterEach(() => http.verify());

  it('posts an ask request and returns the typed body', () => {
    let out: AskResponse | undefined;
    api.ask({ collection_id: 'ornek-sirket', question: 'Promosyon ne zaman?' }).subscribe(r => (out = r));
    const req = http.expectOne('/api/ask');
    expect(req.request.method).toBe('POST');
    expect(req.request.body).toEqual({ collection_id: 'ornek-sirket', question: 'Promosyon ne zaman?' });
    req.flush(askResponse({ kind: 'clarify' }));
    expect(out?.kind).toBe('clarify');
  });

  it('keeps the slashes of a clause id as path segments and encodes each segment', () => {
    api.clause('ornek-sirket', 'egitim/2025/limit', 'tr').subscribe();
    http.expectOne('/api/clauses/ornek-sirket/egitim/2025/limit?lang=tr').flush(clauseView());
    api.clause('clef', 'a b/c', 'en').subscribe();
    http.expectOne('/api/clauses/clef/a%20b/c?lang=en').flush(clauseView());
  });

  it('maps a problem response to ApiError', () => {
    let err: ApiError | undefined;
    api.ask({ collection_id: 'clef', question: 'x' }).subscribe({ error: e => (err = e) });
    http.expectOne('/api/ask').flush({ code: 'llm_unavailable', detail: 'down' },
      { status: 503, statusText: 'x', headers: { 'Retry-After': '5' } });
    expect(err).toEqual({ status: 503, code: 'llm_unavailable', detail: 'down', retryAfter: 5 });
  });

  it('maps a network failure to code "network"', () => {
    let err: ApiError | undefined;
    api.collections().subscribe({ error: e => (err = e) });
    http.expectOne('/api/collections').error(new ProgressEvent('error'));
    expect(err?.code).toBe('network');
  });
});
