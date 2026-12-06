import { TestBed } from '@angular/core/testing';
import { HandbookApi } from '../api/handbook-api';
import {
  FakeHandbookApi,
  askResponse,
  clarifyResponse,
  collections,
  dateClarifyResponse,
} from '../api/testing';
import { AskStore } from './ask-store';

describe('AskStore', () => {
  let fake: FakeHandbookApi;
  let store: AskStore;

  beforeEach(() => {
    fake = new FakeHandbookApi();
    TestBed.configureTestingModule({ providers: [{ provide: HandbookApi, useValue: fake }] });
    store = TestBed.inject(AskStore);
    store.load();
    fake.collections$.next(collections());
  });

  it('load makes the first collection active', () => {
    expect(store.collections().length).toBe(2);
    expect(store.activeCollection()?.id).toBe('ornek-sirket');
    expect(store.status()).toBe('idle');
  });

  it('submit goes loading then done and keeps the question', () => {
    store.selectCollection('ornek-sirket');
    store.submit('Promosyon ne zaman?');
    expect(store.status()).toBe('loading');
    fake.ask$.next(askResponse({ kind: 'clarify' }));
    expect(store.status()).toBe('done');
    expect(store.question()).toBe('Promosyon ne zaman?');
    expect(store.response()?.kind).toBe('clarify');
  });

  it('ignores a second submit while loading', () => {
    store.submit('a');
    store.submit('a');
    expect(fake.askCalls.length).toBe(1);
  });

  it('chooseOption resends the original question with the clause ids', () => {
    store.submit('Promosyon ne zaman?');
    fake.ask$.next(clarifyResponse());
    store.chooseOption({ label: 'Terfi', clause_ids: ['kariyer/terfi'] });
    expect(fake.askCalls[1]).toEqual({
      collection_id: 'ornek-sirket',
      question: 'Promosyon ne zaman?',
      clarification: { clause_ids: ['kariyer/terfi'] },
    });
    expect(store.question()).toBe('Promosyon ne zaman?');
  });

  it('submitDate resends the original question with the date', () => {
    store.submit('Limit ne kadar?');
    fake.ask$.next(dateClarifyResponse());
    store.submitDate('2025-12-31');
    expect(fake.askCalls[1].question).toBe('Limit ne kadar?');
    expect(fake.askCalls[1].clarification).toEqual({ date: '2025-12-31' });
  });

  it('an error keeps the question and retry sends the identical request', () => {
    store.submit('Promosyon ne zaman?');
    fake.ask$.error({ status: 503, code: 'llm_unavailable', detail: '', retryAfter: 5 });
    expect(store.status()).toBe('error');
    expect(store.error()?.code).toBe('llm_unavailable');
    expect(store.question()).toBe('Promosyon ne zaman?');
    store.retry();
    expect(fake.askCalls.length).toBe(2);
    expect(fake.askCalls[1]).toBe(fake.askCalls[0]);
  });

  it('pickSample switches the collection and submits', () => {
    store.pickSample('clef', 'İzinler nasıl birikiyor?');
    expect(store.activeCollection()?.id).toBe('clef');
    expect(store.question()).toBe('İzinler nasıl birikiyor?');
    expect(fake.askCalls[0]).toEqual({ collection_id: 'clef', question: 'İzinler nasıl birikiyor?' });
  });

  it('a new question discards an open clarification', () => {
    store.submit('Promosyon ne zaman?');
    fake.ask$.next(clarifyResponse());
    store.submit('Maaş bordromu nereden indirebilirim?');
    expect(fake.askCalls[1].clarification).toBeUndefined();
    expect('clarification' in fake.askCalls[1]).toBe(false);
    expect(store.question()).toBe('Maaş bordromu nereden indirebilirim?');
  });

  it('ignores chooseOption, submitDate and retry while loading', () => {
    store.submit('Promosyon ne zaman?');
    store.chooseOption({ label: 'Terfi', clause_ids: ['kariyer/terfi'] });
    store.submitDate('2025-12-31');
    store.retry();
    expect(fake.askCalls.length).toBe(1);
  });

  it('switching the collection drops the open exchange', () => {
    store.submit('Promosyon ne zaman?');
    fake.ask$.next(clarifyResponse());
    store.selectCollection('clef');
    expect(store.activeCollection()?.id).toBe('clef');
    expect(store.response()).toBeNull();
    expect(store.status()).toBe('idle');
  });

  it('a failed collection load is an error', () => {
    const f = new FakeHandbookApi();
    TestBed.resetTestingModule();
    TestBed.configureTestingModule({ providers: [{ provide: HandbookApi, useValue: f }] });
    const s = TestBed.inject(AskStore);
    s.load();
    f.collections$.error({ status: 0, code: 'network', detail: 'down', retryAfter: null });
    expect(s.status()).toBe('error');
    expect(s.error()?.code).toBe('network');
  });
});
