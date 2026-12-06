# Reading guide to the Angular UI

This guide is for readers new to Angular who already know React and Next.js. It walks
through the code in `web/src/app/` one concept at a time. Every section names the file
and the symbol where this project uses the concept, quotes a few lines of the real code,
explains what they do and why, and gives the closest React or Next.js equivalent in one
line. Line numbers refer to the files as they are at the time of writing.

The application is a single page. `App` (the shell) holds five child components:
`AskForm` (collection selector, sample chips, question input), `AnswerView` (status,
answer, citations, clarification controls, fallback passages), `ComparePanel` (three
retrieval rankings side by side), `RunFooter` (timings, model, prompt version, trace id)
and `SourceDrawer` (the cited clause inside its document). One service, `AskStore`, holds
the state of the question and answer; another, `HandbookApi`, talks HTTP to the API.

Versions: Angular 22.3, RxJS 7.8, TypeScript 6.0, Vitest 5 with jsdom, Playwright 1.65
(`web/package.json`).

## 1. Standalone components and the bootstrap

`web/src/main.ts` starts the application:

```ts
bootstrapApplication(App, appConfig)
  .catch((err) => console.error(err));
```

`web/src/app/app.config.ts` lists the application-wide providers:

```ts
export const appConfig: ApplicationConfig = {
  providers: [provideBrowserGlobalErrorListeners(), provideHttpClient()],
};
```

Every component in this project is standalone: there is no `NgModule` anywhere. A
standalone component declares what its template uses in its own `imports` array. `App`
(`app.ts`, lines 9-14) imports the five child components, and `AskForm` imports
`ReactiveFormsModule`. If a component used `<app-run-footer />` without importing
`RunFooter`, the compiler would reject the template. Since Angular 19, components are
standalone by default, which is why no `standalone: true` flag appears.

`provideHttpClient()` registers `HttpClient` so that `HandbookApi` can inject it.
`provideBrowserGlobalErrorListeners()` forwards the window's `error` and
`unhandledrejection` events to Angular's `ErrorHandler`.

The `selector` of each component (`app-root`, `app-ask-form`, ...) is the HTML tag used to
place it. `app-root` is the tag in `src/index.html` that the bootstrap replaces.

React equivalent: `createRoot(document.getElementById('root')).render(<Providers><App /></Providers>)`,
with each component importing the components it renders.

## 2. Signals, `computed`, `effect` and `untracked`

A signal is a value container that tracks who reads it. Calling it (`store.status()`)
reads the value; `set()` and `update()` write it. Anything that read the signal inside a
reactive context (a template, a `computed`, an `effect`) is notified when it changes.

**State in `AskStore`** (`ask/ask-store.ts`, lines 12-34). The writable signals are
private and the public API exposes read-only views:

```ts
private readonly _status = signal<AskStatus>('idle');
private readonly _response = signal<AskResponse | null>(null);
...
readonly status = this._status.asReadonly();
readonly response = this._response.asReadonly();
```

Only the store's own methods can change state; components can only read it. This is the
same idea as exposing a state value but not its setter from a custom hook.

**Derived state with `computed`** (lines 27-29):

```ts
readonly activeCollection = computed(
  () => this._collections().find(c => c.id === this._activeId()) ?? null,
);
```

A `computed` re-runs lazily when one of the signals it read has changed, and caches the
result otherwise. `RunFooter.timings` (`footer/run-footer.ts`, lines 42-45) is another
`computed`: it turns `response().timings_ms` into an ordered list of stages.
React equivalent: `useMemo(() => ..., [collections, activeId])`, but the dependency list is
discovered automatically instead of written by hand.

**The question signal that always notifies** (line 21):

```ts
private readonly _question = signal('', { equal: () => false });
```

By default a signal ignores a `set()` with a value equal to the current one, and nobody is
notified. Here the equality function always answers "different", so every `set()` notifies
readers, even with the same text. This matters in two places:

- `resend()` (lines 98-104) reads the question and sets the very same text again before it
  sends a clarification. The `AskForm` effect (below) then writes the stored question back
  into the input, so after a clarification round the input shows the original question,
  not whatever was typed meanwhile (for example the same text with extra spaces, which
  `editQuestion` treats as the same question).
- `submit()` sets the question on every submit. With the default equality, asking the same
  question twice would not re-run the `ComparePanel` effect, and an open comparison would
  not reload.

**Side effects with `effect`.** An effect runs once, records the signals it read, and runs
again whenever one of them changes. Effects created in a component run as part of
Angular's change detection. Three components use them:

- `AskForm` (`ask/ask-form.ts`, lines 74-80) copies store state into the form:

  ```ts
  effect(() => {
    this.form.controls.question.setValue(this.store.question());
  });
  ```

  The first effect uses `{ emitEvent: false }` so that setting the selector does not fire
  `valueChanges` and call `selectCollection` again. The question effect does emit, so
  `editQuestion` runs with the text the store just set; `editQuestion` returns early
  because the text equals the current question, so nothing loops. Angular's
  `EventEmitter.emit` runs its subscribers outside the reactive context, so the signals
  that `editQuestion` reads do not become dependencies of the effect.
- `AnswerView` (`ask/answer-view.ts`, lines 121-126) clears the typed date whenever a new
  response arrives, so a date typed for one clarification does not carry over to the next.
- `ComparePanel` (`compare/compare-panel.ts`, lines 115-120) reloads the comparison when the
  panel opens and when the question or collection changes while it is open.

**`untracked`.** Inside `untracked(() => ...)` signal reads are not recorded as
dependencies. The effects read their triggers first and then do the work untracked:

```ts
effect(() => {
  this.collectionId();
  this.clauseId();
  untracked(() => {
    this.lang.set('tr');
    this.hasOriginal.set(false);
    this.load();
  });
});
```

In `SourceDrawer` (`source/source-drawer.ts`, lines 101-109) this changes behaviour:
`load()` reads `this.lang()`. Without `untracked`, `lang` would become a dependency, and
pressing the language toggle would re-run the effect, which resets `lang` to `'tr'`. In
`AnswerView` the untracked body only writes a signal, and writing does not create a
dependency, so `untracked` there documents intent rather than changing behaviour. In
`ComparePanel` it keeps the dependency list to exactly the three reads above it, so a
future read inside `load()` or `cancel()` cannot quietly add a trigger.

React equivalent: `useEffect` with an explicit dependency array; `untracked` is what you
get by leaving a value out of that array (or reading it from a ref).

## 3. Dependency injection

Angular creates services and hands them to whoever asks. A class marked `@Injectable`
can be requested with `inject()`:

```ts
@Injectable({ providedIn: 'root' })
export class AskStore {
  private readonly api = inject(HandbookApi);
```

`providedIn: 'root'` (`ask-store.ts` line 8, `api/handbook-api.ts` line 28) registers one
instance for the whole application, created on first use. Every component that calls
`inject(AskStore)` (`App`, `AskForm`, `AnswerView`, `ComparePanel`, `RunFooter`) receives the
same object, which is how they share state without passing props.

`inject()` only works in an injection context: a field initializer or the constructor of
a class that Angular creates. All injections in this project are field initializers.
`SourceDrawer` also injects a built-in token: `inject(DOCUMENT)` (line 85) gives the
`document` object without touching the global, and `ComparePanel` injects `DestroyRef`
(line 121) to register cleanup.

Providers can be replaced, which is what makes the tests simple. `ask-store.spec.ts`
(line 18) swaps the real API for a fake:

```ts
TestBed.configureTestingModule({ providers: [{ provide: HandbookApi, useValue: fake }] });
```

Every class that injects `HandbookApi` now receives the fake.
React equivalent: a context provider plus `useContext`; swapping the provider value in a
test is the same move as `{ provide: ..., useValue: ... }`.

## 4. Reactive Forms and validators

`AskForm` (`ask/ask-form.ts`, lines 63-69) builds the form model in TypeScript:

```ts
protected readonly form = new FormGroup({
  collectionId: new FormControl('', { nonNullable: true }),
  question: new FormControl('', {
    nonNullable: true,
    validators: [Validators.required, Validators.maxLength(MAX_QUESTION_LENGTH), notBlank],
  }),
});
```

The template binds to it with `[formGroup]="form"` and `formControlName="question"`.
`nonNullable: true` makes the value type `string` instead of `string | null`, and makes
`reset()` return to the initial value.

`Validators.required` rejects an empty string but accepts spaces, so the project adds a
custom validator (lines 8-10):

```ts
function notBlank(control: AbstractControl<string>): ValidationErrors | null {
  return control.value.trim() === '' ? { blank: true } : null;
}
```

A validator returns `null` when the value is valid and an error object otherwise. The
form's `invalid` flag turns true when any validator of any control returns an error. The
Ask button uses it: `[disabled]="form.invalid || store.status() === 'loading'"` (line 54).
`submit()` (lines 89-92) checks the same two conditions again and passes the trimmed text
to the store.

The form talks back to the store through `valueChanges`, an Observable of the control's
value (lines 84-86):

```ts
this.form.controls.question.valueChanges
  .pipe(takeUntilDestroyed())
  .subscribe(text => this.store.editQuestion(text));
```

Typing therefore calls `AskStore.editQuestion`, which discards an open clarification
when the text differs from the question it belongs to (`ask-store.ts`, lines 62-69).
`takeUntilDestroyed()` completes the subscription when the component is destroyed.

The direction of data is deliberate: typing changes only the form, and the store pushes
into the form only when it sets the question itself (sample chips, clarification rounds).

React equivalent: React Hook Form with a resolver, or controlled inputs with `useState`
and a validation function; `valueChanges` is the `onChange` handler.

## 5. HttpClient, Observables and error mapping

`HandbookApi` (`api/handbook-api.ts`) wraps the four endpoints. Each method returns an
RxJS `Observable` built by `HttpClient`:

```ts
ask(req: AskRequest): Observable<AskResponse> {
  return this.mapError(this.http.post<AskResponse>('/api/ask', req));
}
```

An Observable from `HttpClient` is lazy: no request is sent until someone subscribes. It
emits one value (the parsed JSON body) and completes, or it fails with an
`HttpErrorResponse`. Unsubscribing before the response arrives cancels the request.

`clause()` (lines 44-50) keeps the slashes of a clause id as path segments and encodes
each segment, and adds `?lang=` through `HttpParams` only when a language is given.

**Error mapping.** `mapError` (lines 52-54) converts every HTTP failure into the
project's own `ApiError` shape, so components never see Angular's error class:

```ts
private mapError<T>(source: Observable<T>): Observable<T> {
  return source.pipe(catchError((e: HttpErrorResponse) => throwError(() => toApiError(e))));
}
```

`toApiError` (lines 14-26) treats status `0` as a network failure (`code: 'network'`),
reads `code` and `detail` from the response body when they are strings, falls back to
`http_<status>` and the status text, and parses a numeric `Retry-After` header into
`retryAfter`. `AnswerView` shows `retryAfter` as "Try again in about N seconds".

**Subscriptions and stale responses.** Components and the store subscribe with an
observer object, `{ next, error }`. Three patterns appear:

- `AskStore.send` (lines 106-118) and `load` (lines 36-50) pipe through `take(1)`. With the
  real `HttpClient` this changes nothing, because the Observable emits once and completes.
  It matters with the test double: `FakeHandbookApi.ask$` (`api/testing.ts`, line 122) is
  one shared `Subject` that never completes, so without `take(1)` every earlier
  subscription would also receive later responses.
- Stale responses are dropped by unsubscribing, not by `take(1)`. `AskStore` keeps the
  current request in `inFlight` and `selectCollection` unsubscribes it (line 54), so an
  answer for the old collection cannot land after a switch. The `isLoading()` guards stop
  a second request from starting while one is running. `ComparePanel.cancel()` (lines
  164-168) unsubscribes before every new comparison and when the component is destroyed.
- `SourceDrawer.load` (lines 117-131) does not use `take(1)`; it unsubscribes the previous
  request before each load and in `ngOnDestroy`.

React equivalent: `fetch` inside a function, with an `AbortController` to cancel and a
`try/catch` that converts the error; an Observable is a cancellable promise that could
emit more than once.

## 6. Change detection, OnPush and why signals matter

Change detection is how Angular decides which templates to re-render. Two defaults of
this Angular version shape it here:

- The application is zoneless. Older Angular versions loaded `zone.js` to patch every
  browser event and timer and re-check the whole tree afterwards. Angular 21 and later
  are zoneless by default; `zone.js` is not in `package.json`, and `app.config.ts` does
  not call `provideZoneChangeDetection`.
- `OnPush` is the default strategy in Angular 22 (the typings of `ChangeDetectionStrategy`
  say so). The components that write `changeDetection: ChangeDetectionStrategy.OnPush`
  state the default explicitly; `App`, which sets nothing, is `OnPush` as well.

An `OnPush` component is re-rendered only when Angular has a reason: an input changed,
an event handler in its template ran, or a signal its template read has changed. When a
template reads `store.status()`, the view becomes a consumer of that signal. When
`AskStore` later calls `_status.set('done')` inside an HTTP callback, Angular marks that
view dirty and schedules a render. Nobody calls a "refresh" method.

This is why the shared state lives in signals and not in plain fields: a plain field
written from an HTTP callback would not tell a zoneless `OnPush` application that
anything changed.

One binding mixes both worlds. In `AskForm`, `form.invalid` is a plain property, not a
signal. The Ask button still updates while the user types, because typing fires an
`input` event whose listener (from the `formControlName` directive) belongs to the
`AskForm` view, and a handled event marks that view for checking.

React equivalent: React re-renders on `setState`; a signal write plays that role, but
Angular re-renders only the views that read the signal, closer to a fine-grained store
with selectors.

## 7. Component inputs and outputs

**Inputs** are declared with `input()` and read like signals. `SourceDrawer`
(`source/source-drawer.ts`, lines 90-92):

```ts
readonly collectionId = input.required<string>();
readonly clauseId = input.required<string>();
readonly closed = output<void>();
```

`input.required` makes the compiler reject a template that does not pass the value. The
parent binds inputs with square brackets and outputs with parentheses (`app.html`,
line 26):

```html
<app-source-drawer [collectionId]="s.collectionId" [clauseId]="s.clauseId" (closed)="source.set(null)" />
```

Because inputs are signals, the drawer's effect re-runs when `clauseId` changes while the
drawer stays open, and the new clause loads.

**Outputs** are declared with `output<T>()` and fired with `.emit(value)`. `AnswerView`
has `citationSelected` and `passageSelected` (lines 118-119); `ComparePanel` has
`rowSelected` (line 103), which emits the clause id the row shows: the first cited
clause of the passage, or its first clause. The shell listens to all three and opens the
drawer (`app.html`, lines 16-20):

```html
<app-answer-view
  (citationSelected)="openSource($event.clause_id)"
  (passageSelected)="openSource($event.clause_ids[0])"
/>
<app-compare-panel (rowSelected)="openSource($event)" />
```

`$event` is the emitted value. `App.openSource` (`app.ts`, lines 24-27) sets the `source`
signal, and `@if (source(); as s)` renders the drawer. Clicking Close emits `closed`, the
shell sets `source` to `null`, and the drawer is destroyed.

React equivalent: inputs are props, outputs are callback props such as `onClose`.

## 8. Control flow blocks

Templates use built-in blocks instead of directives:

- `@if (cond; as name) { ... } @else if (...) { ... } @else { ... }` renders a branch and
  can bind the condition's value to a local name. `SourceDrawer` (lines 41-79) shows the
  error, then the loaded view, then a loading message.
- `@for (c of v.document; track c.clause_id) { ... }` repeats a block. `track` is
  required and tells Angular how to recognise an item between renders, like React's
  `key`. `@empty` renders when the list is empty (`ComparePanel`, lines 66-68).
- `@switch (store.status()) { @case ('loading') { ... } ... }` picks one case
  (`AnswerView`, lines 17-109).

React equivalent: `cond && <X />`, ternaries, and `list.map(item => <X key={...} />)`.

## 9. Smaller template and component features

- `[attr.data-testid]="..."` and `[attr.aria-expanded]="open()"` set HTML attributes
  rather than DOM properties; plain `data-testid="..."` is a static attribute.
- `$any($event.target).value` (`AnswerView`, line 67) switches off template type checking
  for one expression, because the event target is typed as a generic `EventTarget`.
- `host: { '(document:keydown.escape)': 'closed.emit()' }` (`SourceDrawer`, line 29) listens
  to a key on the whole document for as long as the drawer exists.
- `viewChild.required('closeButton')` (line 86) gives a signal holding the element marked
  `#closeButton`, and `afterNextRender` (line 100) focuses it once the drawer is on screen.
  The drawer remembers `document.activeElement` at creation (line 87) and focuses it
  again in `ngOnDestroy`, so focus returns to the citation that opened it.
- Cleanup comes in two styles: the `OnDestroy` interface with `ngOnDestroy()` in
  `SourceDrawer`, and `inject(DestroyRef).onDestroy(...)` in `ComparePanel`.
- `ComparePanel` keeps its CSS in the `styles` field; Angular scopes component styles to
  the component by default.
- During `ng serve`, `web/proxy.conf.json` forwards `/api` to `http://localhost:8000`, which
  is why `HandbookApi` uses relative URLs.

React equivalent: `useRef` plus `useLayoutEffect` for focus, a `keydown` listener added in
`useEffect`, and CSS Modules for scoped styles.

## 10. The unit test setup

`npm test -- --watch=false` runs `ng test`, which uses the `@angular/build:unit-test`
builder (`angular.json`). It runs Vitest in jsdom; `tsconfig.spec.json` adds
`vitest/globals`, so `describe`, `it`, `expect` and `vi` need no import.

`TestBed` builds a small Angular environment for each test. Two styles appear.

**Real `HttpClient` against a mock backend** (`api/handbook-api.spec.ts`, lines 12-20, and
`app.spec.ts`):

```ts
TestBed.configureTestingModule({
  providers: [provideHttpClient(), provideHttpClientTesting()],
});
api = TestBed.inject(HandbookApi);
http = TestBed.inject(HttpTestingController);
```

`provideHttpClientTesting()` replaces the network with `HttpTestingController`. A test
subscribes, then claims the request with `http.expectOne('/api/ask')`, checks its method
and body, and answers it with `flush(body)` or `flush(body, { status: 503, ... })`.
`afterEach(() => http.verify())` fails the test if a request was left unanswered.

**A fake service** (`api/testing.ts`, lines 118-157). `FakeHandbookApi` has the same
methods as `HandbookApi` but returns RxJS `Subject`s that the test drives by hand
(`fake.ask$.next(...)`, `fake.ask$.error(...)`) and records every call (`askCalls`,
`compareCalls`, `clauseCalls`). The store, form, answer view, compare panel and drawer
specs install it with `{ provide: HandbookApi, useValue: fake }`. The same file has
builders such as `askResponse()`, `clarifyResponse()` and `clauseView()` that fill every
field with a default and accept overrides.

**Component tests** create a fixture, query the DOM by `data-testid`, and wait for
rendering with `await fixture.whenStable()` rather than calling `detectChanges()`.
`source-drawer.spec.ts` (lines 19-31) wraps the drawer in a small `Host` component so that
inputs, the `closed` output and focus return can be tested through a real parent.
Outputs can also be observed directly, for example
`fixture.componentInstance.citationSelected.subscribe(...)` in `answer-view.spec.ts`
(line 88). `ask-form.spec.ts` uses `vi.spyOn(store, 'submit')` and `it.each` for the
validator cases.

React equivalent: React Testing Library with Vitest; `HttpTestingController` plays the role
of MSW, and the fake service is a mocked module.

## 11. Browser tests and the `data-testid` convention

`web/e2e/` holds Playwright tests that drive a real browser against the running stack
(`playwright.config.ts`: base URL `http://localhost:8080` unless `E2E_BASE_URL` is set,
one worker, Chromium). The stack is started outside Playwright. `e2e/ask.ts` is a helper
that picks a collection, types a question, clicks Ask and waits for an answer or the
error panel. `e2e/flows.spec.ts` covers the clarification flow with the source drawer,
the personal-record case with the English original, the date clarification, the compare
panel, a failed request followed by Retry (using `page.route` to abort the first call),
and the absence of horizontal scrolling at 375 px. `e2e/screenshots.spec.ts` is skipped
unless `E2E_LIVE=1`.

Every element a test touches carries a `data-testid`, and both the unit tests and the
browser tests select by it (`page.getByTestId('ask-button')`). Extra facts that tests
need are exposed as data attributes too: `data-collection` on sample chips,
`data-method`, `data-rank` and `data-cited` on comparison rows, and `data-stage` on timings.
This keeps tests independent of CSS classes and visible wording.

## How a question flows through the code

1. The user types into the question input. The `formControlName` directive updates the
   form control, the validators run, and `valueChanges` calls `AskStore.editQuestion`,
   which does nothing unless a clarification is open.
2. The user clicks Ask. The form's `(ngSubmit)` calls `AskForm.submit()`, which checks
   `form.invalid` and the loading status, then calls `store.submit(trimmedText)`.
3. `AskStore.submit` reads `activeCollection()`, sets `_question`, and calls `send()` with
   `{ collection_id, question }`.
4. `send()` stores the request in `lastRequest` (for Retry), sets `_status` to
   `'loading'`, clears `_response` and `_error`, and subscribes to `api.ask(request)`.
5. `HandbookApi.ask` posts to `/api/ask`. On failure, `mapError` turns the
   `HttpErrorResponse` into an `ApiError`.
6. On success the store sets `_response` and `_status = 'done'`; on failure `fail()` sets
   `_error` and `_status = 'error'`.
7. Each signal write notifies the views that read it. `AnswerView` switches from
   "Searching the handbook..." to the answer, `RunFooter` recomputes `timings`, the Ask
   button is re-enabled, and an open `ComparePanel` has already reloaded because
   `question` changed in step 3.
8. Clicking a citation emits `citationSelected`; `App.openSource` sets `source`, and the
   drawer loads the clause through `HandbookApi.clause`.

## Clarification round

1. The API answers with `kind: 'clarify'` and a `clarification` prompt that expects either
   an option or a date (`ClarificationPrompt` in `api/models.ts`).
2. `AnswerView` shows the prompt. For `expects: 'option'` it renders one button per
   option; for `expects: 'date'` it renders a date input whose value lives in the local
   `date` signal, and a Continue button that stays disabled while `date()` is empty.
3. Clicking an option calls `store.chooseOption(option)`; Continue calls
   `store.submitDate(date())`. Both call `resend()`.
4. `resend()` reads the original question from `_question`, sets it again (which, thanks
   to `equal: () => false`, makes the form show the original question), and sends the
   same question with `clarification: { clause_ids }` or `clarification: { date }`.
5. The new response replaces the clarification. The `AnswerView` effect clears `date`, so
   a later date prompt starts empty.
6. If the user instead types a different question while the clarification is open,
   `editQuestion` drops the clarification without sending anything, and the next Ask
   sends a plain request with no `clarification` field. Switching the collection drops it
   as well.

## Eight questions to answer

1. Why does `AskStore` keep its writable signals private and expose them through
   `asReadonly()`, and what would go wrong if a component could call `_status.set()`?
2. What exactly does `{ equal: () => false }` on `_question` change, and which visible
   behaviour would break if it were removed?
3. In the `SourceDrawer` effect, which signal would become a dependency without
   `untracked`, and what would the user see when pressing the language toggle?
4. The `AskForm` question effect calls `setValue` without `{ emitEvent: false }`. Why does
   this not end in an endless loop between the form and the store?
5. `AskStore` pipes every request through `take(1)`. Is that what prevents a stale answer
   from appearing after the collection is switched? If not, what does?
6. The application has no `zone.js`. How does the answer appear on screen after the HTTP
   response arrives, and why does the Ask button still enable itself while the user
   types even though `form.invalid` is not a signal?
7. How does a click on a citation inside `AnswerView` end up opening `SourceDrawer`, and
   why does `AnswerView` not open the drawer itself?
8. Why do most specs replace `HandbookApi` with `FakeHandbookApi` while
   `handbook-api.spec.ts` and `app.spec.ts` use `provideHttpClientTesting`, and what does
   each approach let a test check that the other does not?
