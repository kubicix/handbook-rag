import { Component, inject } from '@angular/core';
import { AnswerView } from './ask/answer-view';
import { AskForm } from './ask/ask-form';
import { AskStore } from './ask/ask-store';

@Component({
  imports: [AskForm, AnswerView],
  selector: 'app-root',
  styleUrl: './app.scss',
  templateUrl: './app.html',
})
export class App {
  constructor() {
    inject(AskStore).load();
  }
}
