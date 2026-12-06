import { ChangeDetectionStrategy, Component, DestroyRef, effect, inject, output, signal, untracked } from '@angular/core';
import { Subscription, take } from 'rxjs';
import { HandbookApi } from '../api/handbook-api';
import { ApiError, CompareResponse, Hit } from '../api/models';
import { AskStore } from '../ask/ask-store';

type Method = 'bm25' | 'dense' | 'hybrid';

const COLUMNS: { method: Method; title: string }[] = [
  { method: 'bm25', title: 'BM25 (keyword)' },
  { method: 'dense', title: 'Dense (vector)' },
  { method: 'hybrid', title: 'Hybrid (RRF)' },
];

@Component({
  selector: 'app-compare-panel',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section>
      <button
        type="button"
        data-testid="compare-toggle"
        [attr.aria-expanded]="open()"
        [disabled]="!store.question()"
        (click)="open.set(!open())"
      >
        {{ open() ? 'Hide' : 'Compare' }} retrieval methods
      </button>

      @if (open()) {
        @if (error(); as err) {
          <div data-testid="compare-error" role="alert">
            <p>The comparison could not be loaded.</p>
            <p>{{ err.detail || err.code }}</p>
            <button type="button" data-testid="compare-retry" (click)="load()">Retry</button>
          </div>
        } @else if (loading()) {
          <p data-testid="compare-loading">Comparing...</p>
        } @else if (result(); as r) {
          <div class="columns">
            @for (col of columns; track col.method) {
              <div data-testid="compare-column" [attr.data-method]="col.method">
                <h3>{{ col.title }}</h3>
                @for (h of r[col.method]; track h.passage_id) {
                  <button
                    type="button"
                    data-testid="compare-row"
                    [attr.data-rank]="h.rank"
                    [attr.data-cited]="isCited(h)"
                    (click)="rowSelected.emit(h)"
                  >
                    <span>{{ h.rank }}.</span>
                    <span>{{ h.doc_title }} - {{ h.heading }}</span>
                    <small>{{ h.clause_ids[0] }}</small>
                    @if (h.version) {
                      <span data-testid="version-badge">{{ h.version }}</span>
                      @if (validity(h); as v) {
                        <small>{{ v }}</small>
                      }
                    }
                  </button>
                } @empty {
                  <p data-testid="compare-empty">No passage found</p>
                }
              </div>
            }
          </div>
        }
      }
    </section>
  `,
  styles: `
    .columns {
      display: grid;
      grid-template-columns: repeat(3, minmax(0, 1fr));
      gap: 1rem;
    }
    @media (max-width: 719.98px) {
      .columns {
        grid-template-columns: minmax(0, 1fr);
      }
    }
    [data-testid='compare-row'] {
      display: block;
      width: 100%;
      text-align: left;
      margin-bottom: 0.5rem;
    }
    [data-cited='true'] {
      border-left: 4px solid currentColor;
    }
  `,
})
export class ComparePanel {
  protected readonly store = inject(AskStore);
  private readonly api = inject(HandbookApi);

  readonly rowSelected = output<Hit>();

  protected readonly columns = COLUMNS;
  protected readonly open = signal(false);
  protected readonly loading = signal(false);
  protected readonly result = signal<CompareResponse | null>(null);
  protected readonly error = signal<ApiError | null>(null);

  private inFlight: Subscription | undefined;

  constructor() {
    // Re-requests when the panel opens and when the question or collection changes while open.
    effect(() => {
      const isOpen = this.open();
      this.store.question();
      this.store.activeCollection();
      untracked(() => (isOpen ? this.load() : this.cancel()));
    });
    inject(DestroyRef).onDestroy(() => this.cancel());
  }

  protected load(): void {
    const collection = this.store.activeCollection();
    const question = this.store.question();
    this.cancel();
    if (!collection || !question) return;
    this.loading.set(true);
    this.error.set(null);
    this.inFlight = this.api
      .compare({ collection_id: collection.id, question, top_n: 3 })
      .pipe(take(1))
      .subscribe({
        next: r => {
          this.result.set(r);
          this.loading.set(false);
        },
        error: (e: ApiError) => {
          this.error.set(e);
          this.loading.set(false);
        },
      });
  }

  protected isCited(h: Hit): boolean {
    const cited = this.store.response()?.citations ?? [];
    return h.clause_ids.some(id => cited.some(c => c.clause_id === id));
  }

  // Open intervals show only the bound that exists.
  protected validity(h: Hit): string {
    if (!h.valid_from && !h.valid_to) return '';
    return `${h.valid_from ?? ''} – ${h.valid_to ?? ''}`.trim();
  }

  private cancel(): void {
    this.inFlight?.unsubscribe();
    this.inFlight = undefined;
    this.loading.set(false);
  }
}
