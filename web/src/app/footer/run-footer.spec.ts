import { ComponentFixture, TestBed } from '@angular/core/testing';
import { HandbookApi } from '../api/handbook-api';
import { FakeHandbookApi, askResponse, collections } from '../api/testing';
import { AskStore } from '../ask/ask-store';
import { RunFooter } from './run-footer';

describe('RunFooter', () => {
  let fake: FakeHandbookApi;
  let store: AskStore;
  let fixture: ComponentFixture<RunFooter>;
  let el: HTMLElement;

  const q = (id: string) => el.querySelector<HTMLElement>(`[data-testid="${id}"]`);
  const timings = () => Array.from(el.querySelectorAll<HTMLElement>('[data-testid="timing"]'));

  async function respond(response: ReturnType<typeof askResponse>): Promise<void> {
    store.submit('Eğitim bütçesi ne kadar?');
    fake.ask$.next(response);
    await fixture.whenStable();
  }

  beforeEach(async () => {
    fake = new FakeHandbookApi();
    TestBed.configureTestingModule({
      imports: [RunFooter],
      providers: [{ provide: HandbookApi, useValue: fake }],
    });
    store = TestBed.inject(AskStore);
    store.load();
    fake.collections$.next(collections());
    fixture = TestBed.createComponent(RunFooter);
    el = fixture.nativeElement as HTMLElement;
    await fixture.whenStable();
  });

  it('renders one timing per stage in the order retrieve, version, generate, validate, total', async () => {
    await respond(
      askResponse({
        timings_ms: { total: 900, validate: 4, generate: 700, version: 2, retrieve: 120 },
        model: 'gemma4:12b',
        prompt_version: 'p4',
        trace_id: 'abc123',
      }),
    );
    expect(timings().map(t => t.dataset['stage'])).toEqual(['retrieve', 'version', 'generate', 'validate', 'total']);
    expect(q('footer-model')?.textContent).toContain('gemma4:12b');
    expect(q('footer-prompt')?.textContent).toContain('p4');
    expect(q('footer-trace')?.textContent).toContain('abc123');
  });

  it('formats milliseconds without decimals and omits stages that are absent', async () => {
    await respond(askResponse({ timings_ms: { retrieve: 123.6, total: 1234.4, rerank: 9 } }));
    expect(timings().map(t => t.dataset['stage'])).toEqual(['retrieve', 'total']);
    expect(timings()[0].textContent).toContain('124 ms');
    expect(timings()[1].textContent).toContain('1234 ms');
    expect(el.textContent).not.toContain('rerank');
    expect(q('footer-trace')?.textContent).toContain('—');
  });

  it('renders nothing before the first response', () => {
    expect(el.children.length).toBe(0);
    expect(q('footer-model')).toBeNull();
  });
});
