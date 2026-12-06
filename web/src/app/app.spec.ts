import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { askResponse, clauseView, collections } from './api/testing';
import { AskStore } from './ask/ask-store';
import { App } from './app';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  it('loads the collections and renders the ask form', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    TestBed.inject(HttpTestingController).expectOne('/api/collections').flush(collections());
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('[data-testid="question-input"]')).not.toBeNull();
    expect((el.querySelector('[data-testid="collection-select"]') as HTMLSelectElement).value).toBe('clef');
    expect(el.querySelectorAll('[data-testid="sample-chip"]').length).toBe(8);
  });

  it('opens the source drawer for a clicked citation and closes it again', async () => {
    const fixture = TestBed.createComponent(App);
    const http = TestBed.inject(HttpTestingController);
    await fixture.whenStable();
    http.expectOne('/api/collections').flush(collections());
    await fixture.whenStable();
    TestBed.inject(AskStore).selectCollection('ornek-sirket');
    TestBed.inject(AskStore).submit('Eğitim bütçesi ne kadar?');
    http.expectOne('/api/ask').flush(
      askResponse({
        answer_text: 'Bütçe 5.000 TL.',
        citations: [{ clause_id: 'egitim/2025/limit', doc_title: 'Eğitim', heading: 'Limit', version: null }],
      }),
    );
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    el.querySelector<HTMLElement>('[data-testid="citation"]')!.click();
    await fixture.whenStable();
    http.expectOne('/api/clauses/ornek-sirket/egitim/2025/limit').flush(clauseView({ document: [] }));
    await fixture.whenStable();
    expect(el.querySelector('[data-testid="source-drawer"]')).not.toBeNull();
    el.querySelector<HTMLElement>('[data-testid="drawer-close"]')!.click();
    await fixture.whenStable();
    expect(el.querySelector('[data-testid="source-drawer"]')).toBeNull();
  });

  it('opens the first clause of a fallback passage row', async () => {
    const fixture = TestBed.createComponent(App);
    const http = TestBed.inject(HttpTestingController);
    await fixture.whenStable();
    http.expectOne('/api/collections').flush(collections());
    await fixture.whenStable();
    TestBed.inject(AskStore).selectCollection('ornek-sirket');
    TestBed.inject(AskStore).submit('Eğitim bütçesi ne kadar?');
    http.expectOne('/api/ask').flush(
      askResponse({
        kind: 'no_basis',
        fallback: true,
        passages: [
          {
            rank: 1, passage_id: 'p1', clause_ids: ['egitim/2025/limit', 'egitim/2025/b'], score: 1,
            doc_id: 'egitim/2025', doc_title: 'Eğitim', heading: 'Limit', text: 'Metin',
            version: null, valid_from: null, valid_to: null, validity_basis: null, basis_question: null,
          },
        ],
      }),
    );
    await fixture.whenStable();
    (fixture.nativeElement as HTMLElement).querySelector<HTMLElement>('[data-testid="passage-row"]')!.click();
    await fixture.whenStable();
    http.expectOne('/api/clauses/ornek-sirket/egitim/2025/limit');
  });
});
