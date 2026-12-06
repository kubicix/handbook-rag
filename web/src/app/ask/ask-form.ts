import { ChangeDetectionStrategy, Component, effect, inject } from '@angular/core';
import { takeUntilDestroyed } from '@angular/core/rxjs-interop';
import { AbstractControl, FormControl, FormGroup, ReactiveFormsModule, ValidationErrors, Validators } from '@angular/forms';
import { AskStore } from './ask-store';

const MAX_QUESTION_LENGTH = 500;

function notBlank(control: AbstractControl<string>): ValidationErrors | null {
  return control.value.trim() === '' ? { blank: true } : null;
}

@Component({
  selector: 'app-ask-form',
  imports: [ReactiveFormsModule],
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    <form [formGroup]="form" (ngSubmit)="submit()">
      <label for="collection-select">Collection</label>
      <select id="collection-select" data-testid="collection-select" formControlName="collectionId">
        @for (c of store.collections(); track c.id) {
          <option [value]="c.id">{{ c.name }}</option>
        }
      </select>
      @if (store.activeCollection(); as active) {
        <span data-testid="collection-kind">{{ active.kind }}</span>
        <span data-testid="collection-license">{{ active.license }}</span>
      }

      <div class="samples">
        @for (c of store.collections(); track c.id) {
          @for (sample of c.sample_questions; track sample) {
            <button
              type="button"
              lang="tr"
              data-testid="sample-chip"
              [attr.data-collection]="c.id"
              (click)="store.pickSample(c.id, sample)"
            >
              {{ sample }}
            </button>
          }
        }
      </div>

      <label for="question-input">Question</label>
      <input
        id="question-input"
        data-testid="question-input"
        lang="tr"
        type="text"
        autocomplete="off"
        formControlName="question"
      />
      <button type="submit" data-testid="ask-button" [disabled]="form.invalid || store.status() === 'loading'">
        Ask
      </button>
    </form>
  `,
})
export class AskForm {
  protected readonly store = inject(AskStore);

  protected readonly form = new FormGroup({
    collectionId: new FormControl('', { nonNullable: true }),
    question: new FormControl('', {
      nonNullable: true,
      validators: [Validators.required, Validators.maxLength(MAX_QUESTION_LENGTH), notBlank],
    }),
  });

  constructor() {
    // The store drives the form when it sets the collection or the question
    // (sample chips, clarification rounds); typing changes only the form.
    effect(() => {
      const id = this.store.activeCollection()?.id ?? '';
      this.form.controls.collectionId.setValue(id, { emitEvent: false });
    });
    effect(() => {
      this.form.controls.question.setValue(this.store.question());
    });
    this.form.controls.collectionId.valueChanges
      .pipe(takeUntilDestroyed())
      .subscribe(id => this.store.selectCollection(id));
    this.form.controls.question.valueChanges
      .pipe(takeUntilDestroyed())
      .subscribe(text => this.store.editQuestion(text));
  }

  protected submit(): void {
    if (this.form.invalid || this.store.status() === 'loading') return;
    this.store.submit(this.form.controls.question.value.trim());
  }
}
