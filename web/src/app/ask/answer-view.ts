import { ChangeDetectionStrategy, Component, effect, inject, output, signal, untracked } from '@angular/core';
import { Citation, Hit, Kind } from '../api/models';
import { AskStore } from './ask-store';

const KIND_LABELS: Record<Kind, string> = {
  answer: 'Answer with source',
  clarify: 'Needs clarification',
  personal_record: 'Personal record needed',
  no_basis: 'Not in the documents',
};

@Component({
  selector: 'app-answer-view',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <section aria-live="polite">
      @switch (store.status()) {
        @case ('loading') {
          <p data-testid="status-loading">Searching the handbook...</p>
        }
        @case ('error') {
          <div data-testid="error-panel" role="alert">
            @if (store.errorOrigin() === 'load') {
              <p>The collections could not be loaded.</p>
            } @else {
              <p>The question could not be answered.</p>
            }
            @if (store.error(); as err) {
              <p>{{ err.detail || err.code }}</p>
              @if (err.retryAfter !== null) {
                <p>Try again in about {{ err.retryAfter }} seconds.</p>
              }
            }
            <button type="button" data-testid="retry-button" (click)="store.retry()">Retry</button>
          </div>
        }
        @case ('done') {
          @if (store.response(); as r) {
            <p data-testid="answer-kind">{{ kindLabel(r.kind) }}</p>
            @if (r.model === 'stub') {
              <span data-testid="stub-badge">Stub model</span>
            }

            @if (r.kind !== 'clarify') {
              <p [attr.lang]="r.answer_lang" data-testid="answer-text">{{ r.answer_text }}</p>
            }

            @if (r.citations.length > 0) {
              <ul>
                @for (c of r.citations; track c.clause_id) {
                  <li>
                    <button type="button" lang="tr" data-testid="citation" (click)="citationSelected.emit(c)">
                      {{ c.doc_title }} - {{ c.heading }}
                    </button>
                  </li>
                }
              </ul>
            }

            @if (r.clarification; as clarification) {
              <p [attr.lang]="r.answer_lang" data-testid="clarify-question">{{ clarification.question }}</p>
              @if (clarification.expects === 'date') {
                <input
                  type="date"
                  data-testid="clarify-date"
                  aria-label="Date"
                  (input)="date.set($any($event.target).value)"
                />
                <button
                  type="button"
                  data-testid="clarify-date-submit"
                  [disabled]="date() === ''"
                  (click)="store.submitDate(date())"
                >
                  Continue
                </button>
              } @else {
                @for (o of clarification.options ?? []; track o.label) {
                  <button type="button" [attr.lang]="r.answer_lang" data-testid="clarify-option" (click)="store.chooseOption(o)">
                    {{ o.label }}
                  </button>
                }
              }
            }

            @if (r.fallback) {
              <p data-testid="fallback-note">
                No checked answer could be produced, so the retrieved passages are listed instead.
              </p>
              <ul data-testid="passage-list">
                @for (p of r.passages; track p.passage_id) {
                  <li>
                    <button
                      type="button"
                      lang="tr"
                      data-testid="passage-row"
                      [disabled]="p.clause_ids.length === 0"
                      (click)="passageSelected.emit(p)"
                    >
                      <strong>{{ p.doc_title }} - {{ p.heading }}</strong>
                      <span>{{ p.text }}</span>
                    </button>
                  </li>
                }
              </ul>
            }
          }
        }
      }
    </section>
  `,
})
export class AnswerView {
  protected readonly store = inject(AskStore);
  protected readonly date = signal('');

  // The app shell opens the source drawer from these outputs.
  readonly citationSelected = output<Citation>();
  readonly passageSelected = output<Hit>();

  constructor() {
    // A date typed for one clarification must not carry over to the next.
    effect(() => {
      this.store.response();
      untracked(() => this.date.set(''));
    });
  }

  protected kindLabel(kind: Kind): string {
    return KIND_LABELS[kind];
  }
}
