import { Injectable, computed, inject, signal } from '@angular/core';
import { Subscription, take } from 'rxjs';
import { HandbookApi } from '../api/handbook-api';
import { ApiError, AskRequest, AskResponse, ClarifyOption, CollectionInfo } from '../api/models';

export type AskStatus = 'idle' | 'loading' | 'done' | 'error';

@Injectable({ providedIn: 'root' })
export class AskStore {
  private readonly api = inject(HandbookApi);

  private readonly _collections = signal<CollectionInfo[]>([]);
  private readonly _activeId = signal<string | null>(null);
  private readonly _status = signal<AskStatus>('idle');
  private readonly _response = signal<AskResponse | null>(null);
  private readonly _error = signal<ApiError | null>(null);
  // Which call produced the error, so the error panel can word its message.
  private readonly _errorOrigin = signal<'load' | 'ask'>('ask');
  // Notifies on every set, even with the same text, so the form re-shows the
  // original question after a clarification round.
  private readonly _question = signal('', { equal: () => false });

  private lastRequest: AskRequest | null = null;
  private inFlight: Subscription | undefined;

  readonly collections = this._collections.asReadonly();
  readonly activeCollection = computed(
    () => this._collections().find(c => c.id === this._activeId()) ?? null,
  );
  readonly status = this._status.asReadonly();
  readonly response = this._response.asReadonly();
  readonly error = this._error.asReadonly();
  readonly errorOrigin = this._errorOrigin.asReadonly();
  readonly question = this._question.asReadonly();

  load(): void {
    if (this.isLoading()) return;
    this._error.set(null);
    this._status.set('loading');
    this.api.collections().pipe(take(1)).subscribe({
      next: list => {
        this._status.set('idle');
        this._collections.set(list);
        if (!list.some(c => c.id === this._activeId())) {
          this._activeId.set(list[0]?.id ?? null);
        }
      },
      error: (e: ApiError) => this.fail(e, 'load'),
    });
  }

  selectCollection(id: string): void {
    if (id === this._activeId() || !this._collections().some(c => c.id === id)) return;
    this.inFlight?.unsubscribe();
    this._activeId.set(id);
    this.lastRequest = null;
    this._response.set(null);
    this._error.set(null);
    this._status.set('idle');
  }

  // Editing the question while a clarification is open discards it; no request is sent.
  editQuestion(text: string): void {
    if (this._response()?.kind !== 'clarify' || text.trim() === this._question().trim()) return;
    this.lastRequest = null;
    this._response.set(null);
    this._error.set(null);
    this._status.set('idle');
  }

  pickSample(collectionId: string, question: string): void {
    if (this.isLoading() || !this._collections().some(c => c.id === collectionId)) return;
    this.selectCollection(collectionId);
    this.submit(question);
  }

  submit(question: string): void {
    const collection = this.activeCollection();
    if (this.isLoading() || !collection) return;
    this._question.set(question);
    this.send({ collection_id: collection.id, question });
  }

  chooseOption(option: ClarifyOption): void {
    this.resend({ clause_ids: option.clause_ids });
  }

  submitDate(isoDate: string): void {
    this.resend({ date: isoDate });
  }

  retry(): void {
    if (this.isLoading()) return;
    if (this.lastRequest) this.send(this.lastRequest);
    else this.load();
  }

  private resend(clarification: NonNullable<AskRequest['clarification']>): void {
    const collection = this.activeCollection();
    if (this.isLoading() || !collection) return;
    const question = this._question();
    this._question.set(question);
    this.send({ collection_id: collection.id, question, clarification });
  }

  private send(request: AskRequest): void {
    this.lastRequest = request;
    this._status.set('loading');
    this._response.set(null);
    this._error.set(null);
    this.inFlight = this.api.ask(request).pipe(take(1)).subscribe({
      next: response => {
        this._response.set(response);
        this._status.set('done');
      },
      error: (e: ApiError) => this.fail(e, 'ask'),
    });
  }

  private fail(e: ApiError, origin: 'load' | 'ask'): void {
    this._error.set(e);
    this._errorOrigin.set(origin);
    this._status.set('error');
  }

  private isLoading(): boolean {
    return this._status() === 'loading';
  }
}
