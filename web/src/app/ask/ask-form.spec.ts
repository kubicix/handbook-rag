import { ComponentFixture, TestBed } from '@angular/core/testing';
import { HandbookApi } from '../api/handbook-api';
import { FakeHandbookApi, clarifyResponse, collections } from '../api/testing';
import { AskForm } from './ask-form';
import { AskStore } from './ask-store';

describe('AskForm', () => {
  let fake: FakeHandbookApi;
  let store: AskStore;
  let fixture: ComponentFixture<AskForm>;
  let el: HTMLElement;

  const q = (id: string) => el.querySelector<HTMLElement>(`[data-testid="${id}"]`);
  const input = () => q('question-input') as HTMLInputElement;
  const button = () => q('ask-button') as HTMLButtonElement;
  const chips = () => Array.from(el.querySelectorAll<HTMLElement>('[data-testid="sample-chip"]'));

  async function type(text: string): Promise<void> {
    input().value = text;
    input().dispatchEvent(new Event('input'));
    await fixture.whenStable();
  }

  beforeEach(async () => {
    fake = new FakeHandbookApi();
    TestBed.configureTestingModule({
      imports: [AskForm],
      providers: [{ provide: HandbookApi, useValue: fake }],
    });
    store = TestBed.inject(AskStore);
    store.load();
    fake.collections$.next(collections());
    // The API lists collections by id, so clef is the default; these specs read ornek-sirket.
    store.selectCollection('ornek-sirket');
    fixture = TestBed.createComponent(AskForm);
    el = fixture.nativeElement as HTMLElement;
    await fixture.whenStable();
  });

  it.each([
    ['empty', ''],
    ['whitespace-only', '   \t '],
    ['501 characters', 'a'.repeat(501)],
  ])('disables Ask for a %s question', async (_name, text) => {
    await type(text);
    expect(button().disabled).toBe(true);
  });

  it('enables Ask for a 500-character question', async () => {
    await type('a'.repeat(500));
    expect(button().disabled).toBe(false);
  });

  it('calls store.submit with the trimmed text', async () => {
    const submit = vi.spyOn(store, 'submit');
    await type('  Promosyon ne zaman?  ');
    expect(button().disabled).toBe(false);
    button().click();
    expect(submit).toHaveBeenCalledWith('Promosyon ne zaman?');
    expect(fake.askCalls[0]).toEqual({ collection_id: 'ornek-sirket', question: 'Promosyon ne zaman?' });
  });

  it('disables Ask while a request is loading', async () => {
    await type('Promosyon ne zaman?');
    button().click();
    await fixture.whenStable();
    expect(button().disabled).toBe(true);
    button().click();
    expect(fake.askCalls.length).toBe(1);
  });

  it('renders the sample chips of every collection', () => {
    expect(chips().length).toBe(8);
    expect(chips().filter(c => c.dataset['collection'] === 'ornek-sirket').length).toBe(4);
    expect(chips().filter(c => c.dataset['collection'] === 'clef').length).toBe(4);
  });

  it('picking a chip selects its collection and submits', async () => {
    const chip = chips().find(c => c.textContent?.includes('İzinler nasıl birikiyor?'));
    chip?.click();
    await fixture.whenStable();
    expect(fake.askCalls[0]).toEqual({ collection_id: 'clef', question: 'İzinler nasıl birikiyor?' });
    expect((q('collection-select') as HTMLSelectElement).value).toBe('clef');
    expect(input().value).toBe('İzinler nasıl birikiyor?');
    expect(q('collection-kind')?.textContent?.trim()).toBe('archive');
  });

  it('marks the sample chips and the question input as Turkish', () => {
    expect(chips().every(c => c.getAttribute('lang') === 'tr')).toBe(true);
    expect(input().getAttribute('lang')).toBe('tr');
  });

  it('shows the collection kind next to the selector', () => {
    expect((q('collection-select') as HTMLSelectElement).value).toBe('ornek-sirket');
    expect(q('collection-kind')?.textContent?.trim()).toBe('fictional');
  });

  it('changing the selector selects that collection in the store', async () => {
    const select = q('collection-select') as HTMLSelectElement;
    select.value = 'clef';
    select.dispatchEvent(new Event('change'));
    await fixture.whenStable();
    expect(store.activeCollection()?.id).toBe('clef');
    expect(q('collection-kind')?.textContent?.trim()).toBe('archive');
  });

  it('keeps the original question in the input after a clarify follow-up', async () => {
    await type('Promosyon ne zaman?');
    button().click();
    fake.ask$.next(clarifyResponse());
    await fixture.whenStable();
    store.chooseOption({ label: 'Terfi', clause_ids: ['kariyer/terfi'] });
    await fixture.whenStable();
    expect(input().value).toBe('Promosyon ne zaman?');
    expect(store.status()).toBe('loading');
    fake.ask$.next(clarifyResponse({ kind: 'answer', clarification: null }));
    await fixture.whenStable();
    expect(input().value).toBe('Promosyon ne zaman?');
    expect(store.response()?.kind).toBe('answer');
  });

  it('a sample pick does not discard anything and shows its question', async () => {
    await type('Promosyon ne zaman?');
    button().click();
    fake.ask$.next(clarifyResponse());
    await fixture.whenStable();
    chips().find(c => c.textContent?.includes('Eğitim bütçesi ne kadar?'))?.click();
    await fixture.whenStable();
    expect(input().value).toBe('Eğitim bütçesi ne kadar?');
    expect(fake.askCalls[1]).toEqual({ collection_id: 'ornek-sirket', question: 'Eğitim bütçesi ne kadar?' });
  });

  it('typing a different question while a clarification is open discards it', async () => {
    await type('Promosyon ne zaman?');
    button().click();
    fake.ask$.next(clarifyResponse());
    await fixture.whenStable();
    expect(store.response()?.kind).toBe('clarify');
    await type('Maaş bordromu nereden indirebilirim?');
    expect(store.response()).toBeNull();
    expect(fake.askCalls.length).toBe(1);
    button().click();
    expect(fake.askCalls[1]).toEqual({
      collection_id: 'ornek-sirket',
      question: 'Maaş bordromu nereden indirebilirim?',
    });
    expect('clarification' in fake.askCalls[1]).toBe(false);
  });
});
