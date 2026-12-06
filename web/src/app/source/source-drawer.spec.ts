import { Component, signal } from '@angular/core';
import { ComponentFixture, TestBed } from '@angular/core/testing';
import { HandbookApi } from '../api/handbook-api';
import { ApiError, ClauseView } from '../api/models';
import { FakeHandbookApi, clauseView } from '../api/testing';
import { SourceDrawer } from './source-drawer';

const DOC = [
  { clause_id: 'egitim/2025/a', heading: 'A', text: 'Birinci madde.' },
  { clause_id: 'egitim/2025/limit', heading: 'Limit', text: 'Yıllık eğitim bütçesi 5.000 TL’dir.' },
  { clause_id: 'egitim/2025/c', heading: 'C', text: 'Üçüncü madde.' },
  { clause_id: 'egitim/2025/d', heading: 'D', text: 'Dördüncü madde.' },
];

function view(overrides: Partial<ClauseView> = {}): ClauseView {
  return clauseView({ text: DOC[1].text, document: DOC, ...overrides });
}

@Component({
  imports: [SourceDrawer],
  template: `
    <button type="button" id="opener">Open</button>
    @if (open()) {
      <app-source-drawer collectionId="ornek-sirket" [clauseId]="clauseId()" (closed)="open.set(false)" />
    }
  `,
})
class Host {
  readonly open = signal(false);
  readonly clauseId = signal('egitim/2025/limit');
}

describe('SourceDrawer', () => {
  let fake: FakeHandbookApi;
  let fixture: ComponentFixture<Host>;
  let el: HTMLElement;

  const q = (id: string) => el.querySelector<HTMLElement>(`[data-testid="${id}"]`);
  const all = (id: string) => Array.from(el.querySelectorAll<HTMLElement>(`[data-testid="${id}"]`));

  async function open(v?: ClauseView): Promise<void> {
    fixture.componentInstance.open.set(true);
    await fixture.whenStable();
    if (v) {
      fake.clauseSubjects[0].next(v);
      await fixture.whenStable();
    }
  }

  beforeEach(async () => {
    fake = new FakeHandbookApi();
    TestBed.configureTestingModule({
      imports: [Host],
      providers: [{ provide: HandbookApi, useValue: fake }],
    });
    fixture = TestBed.createComponent(Host);
    document.body.appendChild(fixture.nativeElement);
    el = fixture.nativeElement as HTMLElement;
    await fixture.whenStable();
  });

  afterEach(() => fixture.nativeElement.remove());

  it('loads the clause and highlights it inside its document', async () => {
    await open(view());
    expect(fake.clauseCalls[0]).toEqual({ collectionId: 'ornek-sirket', clauseId: 'egitim/2025/limit', lang: undefined });
    expect(q('source-drawer')?.getAttribute('role')).toBe('dialog');
    expect(all('clause-active').length).toBe(1);
    expect(q('clause-active')?.textContent).toContain('Yıllık eğitim bütçesi');
    expect(all('clause-other').length).toBe(3);
  });

  it('shows licence, translation badge, version and validity in the meta block', async () => {
    await open(
      view({
        license: 'CC0',
        translation_status: 'machine',
        version: '2025-01',
        valid_from: '2025-01-01',
        valid_to: '2025-12-31',
        source_path: 'tr/egitim.md',
      }),
    );
    const meta = q('source-meta')?.textContent ?? '';
    expect(meta).toContain('CC0');
    expect(meta).toContain('2025-01');
    expect(meta).toContain('2025-01-01');
    expect(meta).toContain('2025-12-31');
    expect(meta).toContain('tr/egitim.md');
    expect(q('translation-badge')?.textContent?.trim()).toBe('Machine translation');
  });

  it('labels original and reviewed clauses', async () => {
    await open(view({ translation_status: 'reviewed' }));
    expect(q('translation-badge')?.textContent?.trim()).toBe('Reviewed translation');
    fixture.componentInstance.clauseId.set('egitim/2025/a');
    await fixture.whenStable();
    fake.clauseSubjects[1].next(view({ translation_status: 'original' }));
    await fixture.whenStable();
    expect(q('translation-badge')?.textContent?.trim()).toBe('Original');
  });

  it('shows a source link only when source_url is set, with rel="noopener" and target="_blank"', async () => {
    await open(view());
    expect(q('source-link')).toBeNull();
    fixture.componentInstance.clauseId.set('egitim/2025/c');
    await fixture.whenStable();
    fake.clauseSubjects[1].next(view({ source_url: 'https://example.org/clef/doc.md' }));
    await fixture.whenStable();
    const link = q('source-link') as HTMLAnchorElement;
    expect(link.getAttribute('href')).toBe('https://example.org/clef/doc.md');
    expect(link.getAttribute('target')).toBe('_blank');
    expect(link.getAttribute('rel')).toContain('noopener');
  });

  it('shows the language toggle only when an original exists and swaps the active text to English', async () => {
    await open(view());
    expect(q('lang-toggle')).toBeNull();
    fixture.componentInstance.clauseId.set('egitim/2025/c');
    await fixture.whenStable();
    fake.clauseSubjects[1].next(
      view({ original: { lang: 'en', heading: 'Limit', text: 'The annual budget is 5,000.' } }),
    );
    await fixture.whenStable();
    q('lang-toggle')!.click();
    await fixture.whenStable();
    expect(fake.clauseCalls[2]).toEqual({ collectionId: 'ornek-sirket', clauseId: 'egitim/2025/c', lang: 'en' });
    const en = [
      { clause_id: 'egitim/2025/a', heading: 'A', text: 'First.' },
      { clause_id: 'egitim/2025/c', heading: 'C', text: 'The annual budget is 5,000.' },
    ];
    fake.clauseSubjects[2].next(view({ clause_id: 'egitim/2025/c', lang: 'en', text: en[1].text, document: en }));
    await fixture.whenStable();
    expect(q('clause-active')?.textContent).toContain('The annual budget is 5,000.');
    expect(q('clause-active')?.getAttribute('lang')).toBe('en');
    expect(q('source-drawer')?.querySelector('h2')?.getAttribute('lang')).toBe('en');
    expect(q('lang-toggle')).not.toBeNull();
    q('lang-toggle')!.click();
    await fixture.whenStable();
    expect(fake.clauseCalls[3].lang).toBeUndefined();
  });

  it('moves focus into the drawer on open and returns it to the citation on close', async () => {
    const opener = el.querySelector<HTMLButtonElement>('#opener')!;
    opener.focus();
    await open(view());
    expect(q('source-drawer')!.contains(document.activeElement)).toBe(true);
    q('drawer-close')!.click();
    await fixture.whenStable();
    expect(q('source-drawer')).toBeNull();
    expect(document.activeElement).toBe(opener);
  });

  it('closes on Escape', async () => {
    await open(view());
    q('source-drawer')!.dispatchEvent(new KeyboardEvent('keydown', { key: 'Escape', bubbles: true }));
    await fixture.whenStable();
    expect(q('source-drawer')).toBeNull();
  });

  it('shows an inline error with a retry when the clause request fails', async () => {
    await open();
    const err: ApiError = { status: 404, code: 'unknown_clause', detail: 'unknown clause', retryAfter: null };
    fake.clauseSubjects[0].error(err);
    await fixture.whenStable();
    expect(q('source-error')?.textContent).toContain('unknown clause');
    q('source-retry')!.click();
    await fixture.whenStable();
    expect(fake.clauseCalls.length).toBe(2);
    fake.clauseSubjects[1].next(view());
    await fixture.whenStable();
    expect(q('source-error')).toBeNull();
    expect(q('clause-active')).not.toBeNull();
  });
});
