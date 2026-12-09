import { ComponentFixture, TestBed } from '@angular/core/testing';
import { HandbookApi } from '../api/handbook-api';
import { Citation, Kind } from '../api/models';
import {
  FakeHandbookApi,
  askResponse,
  clarifyResponse,
  collections,
  dateClarifyResponse,
} from '../api/testing';
import { AnswerView } from './answer-view';
import { AskStore } from './ask-store';

describe('AnswerView', () => {
  let fake: FakeHandbookApi;
  let store: AskStore;
  let fixture: ComponentFixture<AnswerView>;
  let el: HTMLElement;

  const q = (id: string) => el.querySelector<HTMLElement>(`[data-testid="${id}"]`);
  const all = (id: string) => Array.from(el.querySelectorAll<HTMLElement>(`[data-testid="${id}"]`));

  async function respond(response: ReturnType<typeof askResponse>): Promise<void> {
    store.submit('Promosyon ne zaman?');
    fake.ask$.next(response);
    await fixture.whenStable();
  }

  beforeEach(async () => {
    fake = new FakeHandbookApi();
    TestBed.configureTestingModule({
      imports: [AnswerView],
      providers: [{ provide: HandbookApi, useValue: fake }],
    });
    store = TestBed.inject(AskStore);
    store.load();
    fake.collections$.next(collections());
    // The API lists collections by id, so clef is the default; these specs read ornek-sirket.
    store.selectCollection('ornek-sirket');
    fixture = TestBed.createComponent(AnswerView);
    el = fixture.nativeElement as HTMLElement;
    await fixture.whenStable();
  });

  it('wraps the answer in a polite live region', () => {
    expect(el.querySelector('[aria-live="polite"]')).not.toBeNull();
  });

  it('shows the loading status while a request is in flight', async () => {
    store.submit('Promosyon ne zaman?');
    await fixture.whenStable();
    expect(q('status-loading')).not.toBeNull();
  });

  it.each([
    ['answer', 'Answer with source'],
    ['clarify', 'Needs clarification'],
    ['personal_record', 'Personal record needed'],
    ['no_basis', 'Not in the documents'],
  ] as [Kind, string][])('labels kind %s', async (kind, label) => {
    await respond(askResponse({ kind, answer_text: 'Metin' }));
    expect(q('answer-kind')?.textContent?.trim()).toBe(label);
  });

  it('shows the answer text', async () => {
    await respond(askResponse({ answer_text: 'Yıllık izin 14 gündür.' }));
    expect(q('answer-text')?.textContent).toContain('Yıllık izin 14 gündür.');
  });

  it('renders one citation button per citation with doc title and heading', async () => {
    const citations: Citation[] = [
      { clause_id: 'izin/yillik-hak', doc_title: 'Yıllık İzin', heading: 'Hak', version: null },
      { clause_id: 'egitim/2025/limit', doc_title: 'Eğitim', heading: 'Limit', version: '2025' },
    ];
    await respond(askResponse({ citations }));
    const buttons = all('citation');
    expect(buttons.length).toBe(2);
    expect(buttons[0].tagName).toBe('BUTTON');
    expect(buttons[0].textContent).toContain('Yıllık İzin');
    expect(buttons[0].textContent).toContain('Hak');
    expect(buttons[1].textContent).toContain('Eğitim');
    expect(buttons[1].textContent).toContain('Limit');
  });

  it('emits the citation when a citation button is clicked', async () => {
    const citation: Citation = { clause_id: 'izin/yillik-hak', doc_title: 'Yıllık İzin', heading: 'Hak', version: null };
    const emitted: Citation[] = [];
    fixture.componentInstance.citationSelected.subscribe(c => emitted.push(c));
    await respond(askResponse({ citations: [citation] }));
    all('citation')[0].click();
    expect(emitted).toEqual([citation]);
  });

  it('renders clarify options as buttons and calls chooseOption on click', async () => {
    await respond(clarifyResponse());
    expect(q('clarify-question')?.textContent).toContain('Which one do you mean?');
    const options = all('clarify-option');
    expect(options.map(o => o.textContent?.trim())).toEqual(['Terfi', 'Banka promosyonu']);
    const choose = vi.spyOn(store, 'chooseOption');
    options[0].click();
    expect(choose).toHaveBeenCalledWith({ label: 'Terfi', clause_ids: ['kariyer/terfi'] });
    expect(fake.askCalls[1]).toEqual({
      collection_id: 'ornek-sirket',
      question: 'Promosyon ne zaman?',
      clarification: { clause_ids: ['kariyer/terfi'] },
    });
  });

  it('renders a date input for expects "date" and submits the ISO value', async () => {
    await respond(dateClarifyResponse());
    expect(all('clarify-option').length).toBe(0);
    const date = q('clarify-date') as HTMLInputElement;
    expect(date.type).toBe('date');
    expect((q('clarify-date-submit') as HTMLButtonElement).disabled).toBe(true);
    date.value = '2025-12-31';
    date.dispatchEvent(new Event('input'));
    await fixture.whenStable();
    (q('clarify-date-submit') as HTMLButtonElement).click();
    expect(fake.askCalls[1].clarification).toEqual({ date: '2025-12-31' });
  });

  it('shows the fallback note and the passage list when fallback is true', async () => {
    const passage = {
      rank: 1, passage_id: 'p1', clause_ids: ['izin/yillik-hak'], score: 1, doc_id: 'izin',
      doc_title: 'Yıllık İzin', heading: 'Hak', text: 'Çalışan yıllık izin hakkı kazanır.',
      version: null, valid_from: null, valid_to: null, validity_basis: null, basis_question: null,
    };
    await respond(askResponse({ kind: 'no_basis', fallback: true, passages: [passage] }));
    expect(q('fallback-note')).not.toBeNull();
    expect(q('passage-list')?.textContent).toContain('Çalışan yıllık izin hakkı kazanır.');
  });

  it('hides the fallback note and passage list when fallback is false', async () => {
    await respond(askResponse({ answer_text: 'x' }));
    expect(q('fallback-note')).toBeNull();
    expect(q('passage-list')).toBeNull();
  });

  it('shows the error panel with a retry button when status is error', async () => {
    store.submit('Promosyon ne zaman?');
    fake.ask$.error({ status: 503, code: 'llm_unavailable', detail: 'Model is busy.', retryAfter: 5 });
    await fixture.whenStable();
    expect(q('error-panel')?.textContent).toContain('Model is busy.');
    expect(q('error-panel')?.textContent).toContain('The question could not be answered.');
    q('retry-button')?.click();
    expect(fake.askCalls.length).toBe(2);
    expect(fake.askCalls[1]).toBe(fake.askCalls[0]);
  });

  it('words the error panel for a failed collections load and retries the load', async () => {
    store.load();
    fake.collections$.error({ status: 0, code: 'network', detail: 'API unreachable.', retryAfter: null });
    await fixture.whenStable();
    expect(q('error-panel')?.textContent).toContain('The collections could not be loaded.');
    expect(q('error-panel')?.textContent).not.toContain('The question could not be answered.');
    q('retry-button')!.click();
    expect(fake.collectionsCalls).toBe(3);
  });

  it('marks the Turkish content with lang="tr"', async () => {
    await respond(
      askResponse({
        answer_text: 'Bütçe 5.000 TL.',
        citations: [{ clause_id: 'egitim/2025/limit', doc_title: 'Eğitim', heading: 'Limit', version: null }],
      }),
    );
    expect(q('answer-text')?.getAttribute('lang')).toBe('tr');
    expect(q('citation')?.getAttribute('lang')).toBe('tr');
  });

  it('marks an English answer with lang="en" and keeps citations Turkish', async () => {
    await respond(
      askResponse({
        answer_lang: 'en',
        answer_text: 'The cap is 6,000 TL.',
        citations: [{ clause_id: 'egitim/2025/limit', doc_title: 'Eğitim', heading: 'Limit', version: null }],
      }),
    );
    expect(q('answer-text')?.getAttribute('lang')).toBe('en');
    expect(q('citation')?.getAttribute('lang')).toBe('tr');
  });

  it('shows the stub badge when response.model is "stub"', async () => {
    await respond(askResponse({ model: 'stub' }));
    expect(q('stub-badge')).not.toBeNull();
  });

  it('hides the stub badge for a real model', async () => {
    await respond(askResponse({ model: 'gemma4:12b' }));
    expect(q('stub-badge')).toBeNull();
  });
});
