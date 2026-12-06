import { DOCUMENT } from '@angular/common';
import {
  ChangeDetectionStrategy,
  Component,
  OnDestroy,
  afterNextRender,
  effect,
  ElementRef,
  inject,
  input,
  output,
  signal,
  untracked,
  viewChild,
} from '@angular/core';
import { Subscription } from 'rxjs';
import { HandbookApi } from '../api/handbook-api';
import { ApiError, ClauseView } from '../api/models';

const BADGES: Record<ClauseView['translation_status'], string> = {
  original: 'Original',
  reviewed: 'Reviewed translation',
  machine: 'Machine translation',
};

@Component({
  selector: 'app-source-drawer',
  changeDetection: ChangeDetectionStrategy.OnPush,
  host: { '(document:keydown.escape)': 'closed.emit()' },
  template: `
    <aside
      data-testid="source-drawer"
      role="dialog"
      aria-labelledby="source-drawer-title"
    >
      <header>
        <h2 id="source-drawer-title" [attr.lang]="view()?.lang">{{ view()?.doc_title ?? 'Source' }}</h2>
        <button #closeButton type="button" data-testid="drawer-close" (click)="closed.emit()">Close</button>
      </header>

      @if (error(); as err) {
        <div data-testid="source-error" role="alert">
          <p>The source could not be loaded.</p>
          <p>{{ err.detail || err.code }}</p>
          <button type="button" data-testid="source-retry" (click)="load()">Retry</button>
        </div>
      } @else if (view(); as v) {
        <div data-testid="source-meta">
          <span data-testid="translation-badge">{{ badge(v) }}</span>
          <p>Licence: {{ v.license }}</p>
          @if (v.version) {
            <p>Version: {{ v.version }}</p>
          }
          @if (v.valid_from || v.valid_to) {
            <p>Valid: {{ v.valid_from ?? '' }} – {{ v.valid_to ?? '' }}</p>
          }
          <p>Source: {{ v.source_path }}</p>
          @if (v.source_url) {
            <a data-testid="source-link" [href]="v.source_url" target="_blank" rel="noopener noreferrer">
              Open the original
            </a>
          }
        </div>

        @if (hasOriginal()) {
          <button type="button" data-testid="lang-toggle" (click)="toggleLang()">
            {{ lang() === 'tr' ? 'Show English original' : 'Show Turkish' }}
          </button>
        }

        @for (c of v.document; track c.clause_id) {
          <section [attr.lang]="v.lang" [attr.data-testid]="c.clause_id === v.clause_id ? 'clause-active' : 'clause-other'">
            <h3>{{ c.heading }}</h3>
            <p>{{ c.text }}</p>
          </section>
        }
      } @else {
        <p data-testid="source-loading">Loading the source...</p>
      }
    </aside>
  `,
})
export class SourceDrawer implements OnDestroy {
  private readonly api = inject(HandbookApi);
  private readonly doc = inject(DOCUMENT);
  private readonly closeButton = viewChild.required<ElementRef<HTMLButtonElement>>('closeButton');
  private readonly opener = this.doc.activeElement as HTMLElement | null;
  private subscription: Subscription | null = null;

  readonly collectionId = input.required<string>();
  readonly clauseId = input.required<string>();
  readonly closed = output<void>();

  protected readonly view = signal<ClauseView | null>(null);
  protected readonly error = signal<ApiError | null>(null);
  protected readonly lang = signal<'tr' | 'en'>('tr');
  protected readonly hasOriginal = signal(false);

  constructor() {
    afterNextRender(() => this.closeButton().nativeElement.focus());
    effect(() => {
      this.collectionId();
      this.clauseId();
      untracked(() => {
        this.lang.set('tr');
        this.hasOriginal.set(false);
        this.load();
      });
    });
  }

  ngOnDestroy(): void {
    this.subscription?.unsubscribe();
    if (this.opener?.isConnected) this.opener.focus();
  }

  protected load(): void {
    this.subscription?.unsubscribe();
    this.error.set(null);
    this.view.set(null);
    const lang = this.lang();
    this.subscription = this.api
      .clause(this.collectionId(), this.clauseId(), lang === 'en' ? 'en' : undefined)
      .subscribe({
        next: (v) => {
          this.view.set(v);
          if (lang === 'tr') this.hasOriginal.set(v.original !== null);
        },
        error: (e: ApiError) => this.error.set(e),
      });
  }

  protected toggleLang(): void {
    this.lang.update((l) => (l === 'tr' ? 'en' : 'tr'));
    this.load();
  }

  protected badge(v: ClauseView): string {
    return BADGES[v.translation_status];
  }
}
