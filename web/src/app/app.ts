import { Component, inject, signal } from '@angular/core';
import { AnswerView } from './ask/answer-view';
import { AskForm } from './ask/ask-form';
import { AskStore } from './ask/ask-store';
import { ComparePanel } from './compare/compare-panel';
import { RunFooter } from './footer/run-footer';
import { SourceDrawer } from './source/source-drawer';

@Component({
  imports: [AskForm, AnswerView, ComparePanel, SourceDrawer, RunFooter],
  selector: 'app-root',
  styleUrl: './app.scss',
  templateUrl: './app.html',
})
export class App {
  protected readonly store = inject(AskStore);
  protected readonly source = signal<{ collectionId: string; clauseId: string } | null>(null);

  constructor() {
    this.store.load();
  }

  // Opens the source drawer for a clause of the active collection.
  openSource(clauseId: string | undefined): void {
    const collection = this.store.activeCollection();
    if (clauseId && collection) this.source.set({ collectionId: collection.id, clauseId });
  }
}
