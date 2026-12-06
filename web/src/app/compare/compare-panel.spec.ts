import { ComponentFixture, TestBed } from '@angular/core/testing';
import { HandbookApi } from '../api/handbook-api';
import { CompareResponse, Hit } from '../api/models';
import { FakeHandbookApi, askResponse, collections, hit } from '../api/testing';
import { AskStore } from '../ask/ask-store';
import { ComparePanel } from './compare-panel';

function threeHits(method: string): Hit[] {
  return [1, 2, 3].map(rank =>
    hit({ rank, passage_id: `${method}-${rank}`, clause_ids: [`${method}/c${rank}`], heading: `${method} ${rank}` }),
  );
}

function comparison(overrides: Partial<CompareResponse> = {}): CompareResponse {
  return {
    bm25: threeHits('bm25'),
    dense: threeHits('dense'),
    hybrid: threeHits('hybrid'),
    timings_ms: {},
    ...overrides,
  };
}

describe('ComparePanel', () => {
  let fake: FakeHandbookApi;
  let store: AskStore;
  let fixture: ComponentFixture<ComparePanel>;
  let el: HTMLElement;

  const q = (id: string) => el.querySelector<HTMLElement>(`[data-testid="${id}"]`);
  const all = (id: string) => Array.from(el.querySelectorAll<HTMLElement>(`[data-testid="${id}"]`));
  const column = (method: string) => el.querySelector<HTMLElement>(`[data-testid="compare-column"][data-method="${method}"]`)!;

  async function open(): Promise<void> {
    q('compare-toggle')!.click();
    await fixture.whenStable();
  }

  async function settle(response: CompareResponse, index = 0): Promise<void> {
    fake.compareSubjects[index].next(response);
    await fixture.whenStable();
  }

  beforeEach(async () => {
    fake = new FakeHandbookApi();
    TestBed.configureTestingModule({
      imports: [ComparePanel],
      providers: [{ provide: HandbookApi, useValue: fake }],
    });
    store = TestBed.inject(AskStore);
    store.load();
    fake.collections$.next(collections());
    // The API lists collections by id, so clef is the default; these specs read ornek-sirket.
    store.selectCollection('ornek-sirket');
    store.submit('Eğitim bütçesi ne kadar?');
    fake.ask$.next(askResponse());
    fixture = TestBed.createComponent(ComparePanel);
    el = fixture.nativeElement as HTMLElement;
    await fixture.whenStable();
  });

  it('makes no request until it is opened', async () => {
    expect(fake.compareCalls.length).toBe(0);
    await open();
    expect(fake.compareCalls).toEqual([
      { collection_id: 'ornek-sirket', question: 'Eğitim bütçesi ne kadar?', top_n: 3 },
    ]);
  });

  it('renders three columns with three ranked rows each', async () => {
    await open();
    await settle(comparison());
    expect(all('compare-column').map(c => c.dataset['method'])).toEqual(['bm25', 'dense', 'hybrid']);
    expect(all('compare-column').map(c => c.querySelector('h3')?.textContent?.trim())).toEqual([
      'BM25 (keyword)',
      'Dense (vector)',
      'Hybrid (RRF)',
    ]);
    for (const m of ['bm25', 'dense', 'hybrid']) {
      const rows = Array.from(column(m).querySelectorAll<HTMLElement>('[data-testid="compare-row"]'));
      expect(rows.map(r => r.dataset['rank'])).toEqual(['1', '2', '3']);
    }
  });

  it('marks rows whose clause is cited in the current answer with data-cited="true"', async () => {
    store.submit('Eğitim bütçesi ne kadar?');
    fake.ask$.next(
      askResponse({ citations: [{ clause_id: 'dense/c2', doc_title: 'Eğitim', heading: 'Limit', version: null }] }),
    );
    await open();
    await settle(comparison());
    const cited = all('compare-row').filter(r => r.dataset['cited'] === 'true');
    expect(cited.length).toBe(1);
    expect(column('dense').contains(cited[0])).toBe(true);
    expect(cited[0].dataset['rank']).toBe('2');
  });

  it('shows and opens the cited clause of a multi-clause hit and keeps it marked as cited', async () => {
    store.submit('Eğitim bütçesi ne kadar?');
    fake.ask$.next(
      askResponse({ citations: [{ clause_id: 'bordro/itiraz', doc_title: 'Bordro', heading: 'İtiraz', version: null }] }),
    );
    const selected: string[] = [];
    fixture.componentInstance.rowSelected.subscribe(id => selected.push(id));
    await open();
    await settle(
      comparison({
        bm25: [hit({ clause_ids: ['bordro/erisim', 'bordro/itiraz', 'bordro/odeme-gunu'], heading: 'Bordro' })],
      }),
    );
    const row = column('bm25').querySelector<HTMLElement>('[data-testid="compare-row"]')!;
    expect(row.dataset['cited']).toBe('true');
    expect(row.textContent).toContain('bordro/itiraz');
    expect(row.textContent).not.toContain('bordro/erisim');
    expect(row.textContent).toContain('+2 more');
    row.click();
    expect(selected).toEqual(['bordro/itiraz']);
  });

  it('shows the first clause of an uncited multi-clause hit', async () => {
    const selected: string[] = [];
    fixture.componentInstance.rowSelected.subscribe(id => selected.push(id));
    await open();
    await settle(comparison({ bm25: [hit({ clause_ids: ['bordro/erisim', 'bordro/itiraz'] })] }));
    const row = column('bm25').querySelector<HTMLElement>('[data-testid="compare-row"]')!;
    expect(row.dataset['cited']).toBe('false');
    expect(row.textContent).toContain('bordro/erisim');
    row.click();
    expect(selected).toEqual(['bordro/erisim']);
  });

  it('shows a version badge and the validity interval for versioned passages', async () => {
    await open();
    await settle(
      comparison({
        bm25: [hit({ version: '2025', valid_from: '2025-01-01', valid_to: '2025-12-31' })],
      }),
    );
    const row = column('bm25').querySelector<HTMLElement>('[data-testid="compare-row"]')!;
    expect(row.querySelector('[data-testid="version-badge"]')?.textContent?.trim()).toBe('2025');
    expect(row.textContent).toContain('2025-01-01 – 2025-12-31');
    expect(column('dense').querySelector('[data-testid="version-badge"]')).toBeNull();
  });

  it('shows "No passage found" in a column with an empty list', async () => {
    await open();
    await settle(comparison({ dense: [] }));
    expect(column('dense').querySelector('[data-testid="compare-empty"]')?.textContent?.trim()).toBe('No passage found');
    expect(column('bm25').querySelector('[data-testid="compare-empty"]')).toBeNull();
  });

  it('requests again when the question changes while the panel is open', async () => {
    await open();
    await settle(comparison());
    store.submit('Promosyon ne zaman?');
    fake.ask$.next(askResponse());
    await fixture.whenStable();
    expect(fake.compareCalls.length).toBe(2);
    expect(fake.compareCalls[1].question).toBe('Promosyon ne zaman?');
    // The stale first response must not overwrite the newer request.
    await settle(comparison({ bm25: [] }), 0);
    expect(all('compare-row').length).toBe(0);
    await settle(comparison(), 1);
    expect(all('compare-row').length).toBe(9);
  });

  it('opens the source drawer when a row is clicked', async () => {
    const selected: string[] = [];
    fixture.componentInstance.rowSelected.subscribe(id => selected.push(id));
    await open();
    await settle(comparison());
    column('dense').querySelectorAll<HTMLElement>('[data-testid="compare-row"]')[1].click();
    expect(selected).toEqual(['dense/c2']);
  });

  it('shows an inline error with a retry when the request fails', async () => {
    await open();
    fake.compareSubjects[0].error({ status: 500, code: 'http_500', detail: 'boom', retryAfter: null });
    await fixture.whenStable();
    expect(q('compare-error')).not.toBeNull();
    q('compare-retry')!.click();
    await fixture.whenStable();
    expect(fake.compareCalls.length).toBe(2);
  });
});
