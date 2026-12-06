# M4 Angular Demo Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: use superpowers:subagent-driven-development
> (recommended) or superpowers:executing-plans to implement this plan task by task.
> Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** A visitor asks a question in the browser, sees the answer with its source
clause, resolves a clarification, and compares the three retrieval methods; the two
browser flows of the brief pass in Playwright and the README screenshots come from a
script.

**Architecture:** One Angular page with standalone components. A signal-based store
owns the request state; a typed `HttpClient` service is the only code that talks to
the API. The page holds no rules: kinds, citations and validation come from the API.
nginx serves the build and proxies `/api`.

**Tech stack:** Angular 22.3 (standalone components, signals, Reactive Forms),
TypeScript, SCSS, the unit-test runner the CLI generates, Playwright 1.65, nginx.

**Spec:** [docs/design.md](../design.md), sections 9, 11 and 13.

## Global Constraints

The list in [docs/roadmap.md](../roadmap.md#global-constraints) is binding. For this
milestone in particular: interface text is English, content is Turkish; browser
tests run in stub mode with `api/tests/fixtures/stub_script_samples.json`; every
element a test touches has a `data-testid`; no UI component library is added.

## Review Focus

- The request fails or times out: the question stays in the form and a retry sends
  the same request. Tasks 2 and 6.
- A clause ID with slashes (`egitim/2025/limit`) in a URL. Task 1.
- The user edits the question while a clarification is open: the clarification is
  discarded and a new question starts. Task 2.
- A double click on Ask: one request. Task 2.
- A long answer or a 500-character question on a 375-pixel-wide screen: no
  horizontal scroll. Task 5.

---

### Task 1: Workspace and typed API client

**Files:**
- Create: `web/` (Angular workspace, application `web`), `web/proxy.conf.json`
- Create: `web/src/app/api/models.ts`, `web/src/app/api/handbook-api.ts`
- Test: `web/src/app/api/handbook-api.spec.ts`

**Interfaces:**
- Produces TypeScript types mirroring design section 9 with the same field names:
  `Kind`, `Hit`, `ClarifyOption`, `Clarification`, `AskRequest`, `Citation`,
  `ClarificationPrompt`, `AskResponse`, `CollectionInfo`, `CompareRequest`,
  `CompareResponse`, `ClauseView`, `ClauseInDoc`, `OriginalText`;
  `ApiError { status: number; code: string; detail: string; retryAfter: number | null }`;
  injectable `HandbookApi` with `collections(): Observable<CollectionInfo[]>`,
  `ask(req: AskRequest): Observable<AskResponse>`,
  `compare(req: CompareRequest): Observable<CompareResponse>`,
  `clause(collectionId: string, clauseId: string, lang?: 'tr' | 'en'): Observable<ClauseView>`.
  Every method maps an `HttpErrorResponse` to `ApiError`; status 0 becomes code `network`.

- [x] **Step 1: Create the workspace.** In the repository root:
  `npx @angular/cli@22 new web --style=scss --ssr=false --routing=false --skip-git`.
  Check `ng version` against ADR 0000. Add `proxy.conf.json` sending `/api` to
  `http://localhost:8000` and wire it into the `serve` target. Run `npm test -- --watch=false`
  once to confirm the generated test passes and note the runner name in `docs/progress.md`.
- [x] **Step 2: Write the failing client tests** (`provideHttpClientTesting`)

```ts
it('posts an ask request and returns the typed body', () => {
  let out: AskResponse | undefined;
  api.ask({ collection_id: 'ornek-sirket', question: 'Promosyon ne zaman?' }).subscribe(r => (out = r));
  const req = http.expectOne('/api/ask');
  expect(req.request.method).toBe('POST');
  expect(req.request.body).toEqual({ collection_id: 'ornek-sirket', question: 'Promosyon ne zaman?' });
  req.flush(askResponse({ kind: 'clarify' }));
  expect(out?.kind).toBe('clarify');
});

it('keeps the slashes of a clause id as path segments and encodes each segment', () => {
  api.clause('ornek-sirket', 'egitim/2025/limit', 'tr').subscribe();
  http.expectOne('/api/clauses/ornek-sirket/egitim/2025/limit?lang=tr').flush(clauseView());
  api.clause('clef', 'a b/c', 'en').subscribe();
  http.expectOne('/api/clauses/clef/a%20b/c?lang=en').flush(clauseView());
});

it('maps a problem response to ApiError', () => {
  let err: ApiError | undefined;
  api.ask({ collection_id: 'clef', question: 'x' }).subscribe({ error: e => (err = e) });
  http.expectOne('/api/ask').flush({ code: 'llm_unavailable', detail: 'down' },
    { status: 503, statusText: 'x', headers: { 'Retry-After': '5' } });
  expect(err).toEqual({ status: 503, code: 'llm_unavailable', detail: 'down', retryAfter: 5 });
});

it('maps a network failure to code "network"', () => {
  let err: ApiError | undefined;
  api.collections().subscribe({ error: e => (err = e) });
  http.expectOne('/api/collections').error(new ProgressEvent('error'));
  expect(err?.code).toBe('network');
});
```

- [x] **Step 3: Run, implement `models.ts` and `handbook-api.ts`, run again.** Expected: 4 passed.
- [x] **Step 4: Commit.** `git commit -m "feat(web): Angular workspace and typed API client"`

---

### Task 2: Ask store, form and answer view

**Files:**
- Create: `web/src/app/ask/ask-store.ts`, `ask-form.ts`, `answer-view.ts` (with templates and styles); Modify: `web/src/app/app.ts`
- Test: `web/src/app/ask/ask-store.spec.ts`, `ask-form.spec.ts`, `answer-view.spec.ts`

**Interfaces:**
- Consumes: `HandbookApi` and the types of Task 1.
- Produces: injectable `AskStore` with read-only signals `collections`,
  `activeCollection`, `status: 'idle' | 'loading' | 'done' | 'error'`, `response`,
  `error`, `question` (the question of the current exchange), and methods `load()`,
  `selectCollection(id)`, `pickSample(collectionId, question)`, `submit(question)`,
  `chooseOption(option: ClarifyOption)`, `submitDate(isoDate: string)`, `retry()`;
  components `AskForm` and `AnswerView`.
- Test IDs: `collection-select`, `collection-kind`, `sample-chip`, `question-input`,
  `ask-button`, `status-loading`, `answer-kind`, `answer-text`, `citation`,
  `clarify-question`, `clarify-option`, `clarify-date`, `clarify-date-submit`,
  `fallback-note`, `passage-list`, `error-panel`, `retry-button`, `stub-badge`.
- Kind labels shown in `answer-kind`: `answer` → "Answer with source",
  `clarify` → "Needs clarification", `personal_record` → "Personal record needed",
  `no_basis` → "Not in the documents".

- [x] **Step 1: Write the failing store tests** (`HandbookApi` replaced by a fake with controllable subjects)

```ts
it('submit goes loading then done and keeps the question', () => {
  store.selectCollection('ornek-sirket'); store.submit('Promosyon ne zaman?');
  expect(store.status()).toBe('loading');
  fake.ask$.next(askResponse({ kind: 'clarify' }));
  expect(store.status()).toBe('done'); expect(store.question()).toBe('Promosyon ne zaman?');
});

it('ignores a second submit while loading', () => {
  store.submit('a'); store.submit('a');
  expect(fake.askCalls.length).toBe(1);
});

it('chooseOption resends the original question with the clause ids', () => {
  store.submit('Promosyon ne zaman?'); fake.ask$.next(clarifyResponse());
  store.chooseOption({ label: 'Terfi', clause_ids: ['kariyer/terfi'] });
  expect(fake.askCalls[1]).toEqual({ collection_id: 'ornek-sirket', question: 'Promosyon ne zaman?',
                                     clarification: { clause_ids: ['kariyer/terfi'] } });
});

it('submitDate resends the original question with the date', () => {
  store.submit('Limit ne kadar?'); fake.ask$.next(dateClarifyResponse());
  store.submitDate('2025-12-31');
  expect(fake.askCalls[1].clarification).toEqual({ date: '2025-12-31' });
});

it('an error keeps the question and retry sends the identical request', () => {
  store.submit('Promosyon ne zaman?'); fake.ask$.error({ status: 503, code: 'llm_unavailable', detail: '', retryAfter: 5 });
  expect(store.status()).toBe('error'); expect(store.question()).toBe('Promosyon ne zaman?');
  store.retry();
  expect(fake.askCalls[1]).toEqual(fake.askCalls[0]);
});

it('pickSample switches the collection and submits', () => {
  store.pickSample('clef', 'İzinler nasıl birikiyor?');
  expect(store.activeCollection()?.id).toBe('clef');
  expect(fake.askCalls[0]).toEqual({ collection_id: 'clef', question: 'İzinler nasıl birikiyor?' });
});

it('a new question discards an open clarification', () => {
  store.submit('Promosyon ne zaman?'); fake.ask$.next(clarifyResponse());
  store.submit('Maaş bordromu nereden indirebilirim?');
  expect(fake.askCalls[1].clarification).toBeUndefined();
});
```

- [x] **Step 2: Run, implement `AskStore`, run again.** Expected: 7 passed.
- [x] **Step 3: Write the failing component tests**

```ts
// ask-form.spec.ts
it('disables Ask for an empty, whitespace-only or 501-character question', ...);   // three cases, button disabled
it('enables Ask for a valid question and calls store.submit with the trimmed text', ...);
it('renders one sample chip per sample question of the active collection', ...);   // 4 chips
it('shows the collection kind next to the selector', ...);                          // "fictional" for ornek-sirket

// answer-view.spec.ts
it.each([['answer', 'Answer with source'], ['clarify', 'Needs clarification'],
         ['personal_record', 'Personal record needed'], ['no_basis', 'Not in the documents']])(
  'labels kind %s', ...);
it('renders one citation button per citation with doc title and heading', ...);
it('renders clarify options as buttons and calls chooseOption on click', ...);
it('renders a date input for expects "date" and submits the ISO value', ...);
it('shows the fallback note and the passage list when fallback is true', ...);
it('shows the error panel with a retry button when status is error', ...);
it('shows the stub badge when response.model is "stub"', ...);
```

- [x] **Step 4: Run, implement the two components, run again.** If the generated
  runner has no `it.each`, write those cases as a loop. `AskForm` is a
  Reactive Form with controls `collectionId` and `question`
  (`Validators.required`, `Validators.maxLength(500)`, and a validator rejecting
  whitespace-only text). `AnswerView` has an `aria-live="polite"` region around the
  answer. Expected: all pass.
- [x] **Step 5: Commit.** `git commit -m "feat(web): ask form, store and answer view for the four kinds"`

---

### Task 3: Source drawer

**Files:**
- Create: `web/src/app/source/source-drawer.ts` (with template and styles); Modify: `answer-view.ts`
- Test: `web/src/app/source/source-drawer.spec.ts`

**Interfaces:**
- Consumes: `HandbookApi.clause`, `ClauseView`.
- Produces: component `SourceDrawer` with inputs `collectionId` and `clauseId` and
  output `closed`; opened by a click on a `citation` button or on a row of the
  passage list.
- Test IDs: `source-drawer`, `clause-active`, `clause-other`, `source-meta`,
  `translation-badge`, `source-link`, `lang-toggle`, `drawer-close`.
- Badge text: `original` → "Original", `reviewed` → "Reviewed translation",
  `machine` → "Machine translation".

- [x] **Step 1: Write the failing tests**

```ts
it('loads the clause and highlights it inside its document', ...);
   // document of 4 clauses -> 1 element clause-active containing the cited text, 3 clause-other
it('shows licence, translation badge, version and validity in the meta block', ...);
it('shows a source link only when source_url is set, with rel="noopener" and target="_blank"', ...);
it('shows the language toggle only when an original exists and swaps the active text to English', ...);
it('moves focus into the drawer on open and returns it to the citation on close', ...);
it('closes on Escape', ...);
it('shows an inline error with a retry when the clause request fails', ...);
```

- [x] **Step 2: Run, implement, run again.** Expected: 7 passed.
- [x] **Step 3: Commit.** `git commit -m "feat(web): source drawer with clause highlight and original text"`

---

### Task 4: Compare panel

**Files:**
- Create: `web/src/app/compare/compare-panel.ts` (with template and styles); Modify: `app.ts`
- Test: `web/src/app/compare/compare-panel.spec.ts`

**Interfaces:**
- Consumes: `HandbookApi.compare`, `AskStore.question`, `AskStore.activeCollection`, `AskStore.response`.
- Produces: component `ComparePanel`, collapsed by default; it requests the
  comparison when opened and again when the question changes while open.
- Test IDs: `compare-toggle`, `compare-column` (attribute `data-method`),
  `compare-row` (attributes `data-rank` and `data-cited`), `version-badge`, `compare-empty`.
- Column titles: "BM25 (keyword)", "Dense (vector)", "Hybrid (RRF)".

- [x] **Step 1: Write the failing tests**

```ts
it('makes no request until it is opened', ...);
it('renders three columns with three ranked rows each', ...);
it('marks rows whose clause is cited in the current answer with data-cited="true"', ...);
it('shows a version badge and the validity interval for versioned passages', ...);
   // hit with version "2025", valid_from 2025-01-01, valid_to 2025-12-31 -> badge "2025", text "2025-01-01 – 2025-12-31"
it('shows "No passage found" in a column with an empty list', ...);
it('requests again when the question changes while the panel is open', ...);
it('opens the source drawer when a row is clicked', ...);
```

- [x] **Step 2: Run, implement, run again.** Expected: 7 passed.
- [x] **Step 3: Commit.** `git commit -m "feat(web): side-by-side comparison of the three retrieval methods"`

---

### Task 5: Page layout, footer and visual design

**Files:**
- Modify: `web/src/app/app.ts` and its template and styles, `web/src/styles.scss`
- Create: `web/src/app/footer/run-footer.ts`
- Test: `web/src/app/footer/run-footer.spec.ts`

**Interfaces:**
- Produces: component `RunFooter` showing stage timings, model, prompt version and
  trace ID of the current response. Test IDs: `timing` (attribute `data-stage`),
  `footer-model`, `footer-prompt`, `footer-trace`.

- [x] **Step 1: Write the failing footer tests**

```ts
it('renders one timing per stage in the order retrieve, version, generate, validate, total', ...);
it('formats milliseconds without decimals and omits stages that are absent', ...);
it('renders nothing before the first response', ...);
```

- [x] **Step 2: Run, implement, run again.** Expected: 3 passed.
- [x] **Step 3: Design the page.** Use the `frontend-design` skill. Fixed points: one
  column up to 960 px, the header names the project and the active collection, the
  form sits above the answer, the compare panel below it, the drawer on the right
  (full width under 720 px). A header note reads "Demo over a fictional company and
  a 2016 archive. Not HR or legal advice." Light and dark colour schemes follow the
  system setting. No horizontal scroll at 375 px with a 500-character question and a
  five-sentence answer; check with the browser at that width.
- [x] **Step 4: Run the unit tests and a production build.** `npm test -- --watch=false`
  and `npx ng build`. Expected: all pass, build without warnings about budgets.
- [x] **Step 5: Commit.** `git commit -m "feat(web): page layout, run footer and visual design"`

---

### Task 6: Web container, browser tests, screenshots, M4 evidence

**Files:**
- Create: `web/Dockerfile`, `web/nginx.conf`; Modify: `compose.yaml` (service `web`, port 8080, profile `app`; service `api` passes `VERSION_TRIGGER_RANK: ${VERSION_TRIGGER_RANK:-2}`)
- Create: `web/playwright.config.ts`, `web/e2e/flows.spec.ts`, `web/e2e/screenshots.spec.ts`
- Create: `scripts/screenshots.sh`, `scripts/screenshots.ps1`
- Modify: `.github/workflows/ci.yml` (jobs `web` and `e2e`)
- Create: `docs/results/M4-ui.md`, `docs/img/*.png`; Modify: `README.md`

**Interfaces:**
- Consumes: the Compose stack in stub mode with
  `STUB_SCRIPT_FILE=./api/tests/fixtures/stub_script_samples.json`,
  `RETRIEVAL_METHOD=hybrid` and `VERSION_TRIGGER_RANK=4` (see Step 3).
- Produces: `http://localhost:8080` serving the demo; Playwright base URL from
  `E2E_BASE_URL` (default `http://localhost:8080`); `screenshots.spec.ts` runs only
  when `E2E_LIVE=1`.

- [x] **Step 1: Write the container files.** `web/Dockerfile`: Node 24 build stage,
  `nginx:alpine` runtime with the build output. `nginx.conf`: serve the application
  with `try_files … /index.html`, proxy `/api/` to `http://api:8000`,
  `proxy_read_timeout 200s` (one date extraction and two generation attempts can
  each take up to the 60-second model timeout).
- [x] **Step 2: Write the failing browser tests**

```ts
test('ambiguous question, choose promotion review, source opens', async ({ page }) => {
  await page.goto('/');
  await page.getByTestId('sample-chip').filter({ hasText: 'Promosyon ne zaman?' }).click();
  await expect(page.getByTestId('answer-kind')).toHaveText('Needs clarification');
  await page.getByTestId('clarify-option').filter({ hasText: /Terfi/ }).click();
  await expect(page.getByTestId('answer-kind')).toHaveText('Answer with source');
  await expect(page.getByTestId('answer-text')).toContainText(/nisan/i);
  await expect(page.getByTestId('question-input')).toHaveValue('Promosyon ne zaman?');
  await page.getByTestId('citation').first().click();
  await expect(page.getByTestId('clause-active')).toContainText('Terfi değerlendirmeleri');
});

test('personal leave balance: no day count, payroll source, English original', async ({ page }) => {
  await page.goto('/');
  await page.getByTestId('sample-chip').filter({ hasText: 'Bugün kaç gün iznim kaldı?' }).click();
  await expect(page.getByTestId('collection-select')).toHaveValue('clef');
  await expect(page.getByTestId('answer-kind')).toHaveText('Personal record needed');
  await expect(page.getByTestId('answer-text')).not.toContainText(/\d+\s*gün/);
  await page.getByTestId('citation').first().click();
  await page.getByTestId('lang-toggle').click();
  await expect(page.getByTestId('clause-active')).toContainText('payroll system');
});

test('versioned question asks for a date and applies it', async ({ page }) => {
  await ask(page, 'ornek-sirket', 'Eğitim desteğinde yıllık üst sınır ne kadar?');
  await page.getByTestId('clarify-date').fill('2025-12-31');
  await page.getByTestId('clarify-date-submit').click();
  await expect(page.getByTestId('answer-text')).toContainText('6.000');
  await expect(page.getByTestId('answer-text')).not.toContainText('9.000');
});

test('compare shows three methods with three rows each', async ({ page }) => {
  await ask(page, 'ornek-sirket', 'Maaş bordromu nereden indirebilirim?');
  await page.getByTestId('compare-toggle').click();
  await expect(page.getByTestId('compare-column')).toHaveCount(3);
  await expect(page.locator('[data-method="hybrid"] [data-testid="compare-row"]')).toHaveCount(3);
  await expect(page.locator('[data-method="hybrid"] [data-cited="true"]')).toHaveCount(1);
});

test('a failed request keeps the question and retry succeeds', async ({ page }) => {
  let first = true;
  await page.route('**/api/ask', route => (first ? ((first = false), route.abort()) : route.continue()));
  await ask(page, 'ornek-sirket', 'Maaş bordromu nereden indirebilirim?');
  await expect(page.getByTestId('error-panel')).toBeVisible();
  await expect(page.getByTestId('question-input')).toHaveValue('Maaş bordromu nereden indirebilirim?');
  await page.getByTestId('retry-button').click();
  await expect(page.getByTestId('answer-kind')).toHaveText('Answer with source');
});

test('no horizontal scroll at 375 px', async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 800 });
  await ask(page, 'ornek-sirket', 'Maaş bordromu nereden indirebilirim?');
  expect(await page.evaluate(() => document.documentElement.scrollWidth <= window.innerWidth)).toBe(true);
});
```

- [x] **Step 3: Run against the stub stack.**
  `LLM_PROVIDER=stub K_CONTEXT=400 CANDIDATE_DEPTH=400 RETRIEVAL_METHOD=hybrid VERSION_TRIGGER_RANK=4 STUB_SCRIPT_FILE=./api/tests/fixtures/stub_script_samples.json docker compose --profile app up --build -d --wait`,
  ingest, then `cd web && npx playwright test e2e/flows.spec.ts`. Fix what fails.
  Why these two settings: the API integration tests run stub mode with BM25 (stub
  dense scores are trigram-hash noise), but "Promosyon ne zaman?" shares no word with
  `kariyer/terfi` and needs hybrid (`hybrid_client` in `api/tests/integration/test_ask.py`).
  Under hybrid the stub ranks `egitim/2026/limit` and `egitim/2025/limit` at clause
  ranks 3 and 4, past the default trigger rank 2, so the date question never comes
  and a sent date is ignored. Trigger rank 4 brings it back. Checked against the API
  on `main` (`3c5818a`) with hybrid and trigger rank 4: the promotion clarify and its
  follow-up citing `kariyer/terfi`, the date clarify, both date follow-ups (2025-12-31
  cites `egitim/2025/limit`, 2026-01-01 cites `egitim/2026/limit`), the leave balance
  (`personal_record`, `vacation-sick/reporting`) and the payslip question
  (`bordro/erisim`) all return as the tests expect. These are stub-only settings: the
  live stack keeps the defaults (hybrid, trigger rank 2).
  A stub script entry applies when its `match` text occurs anywhere in the user prompt,
  passages included, so a question with no entry of its own can still get a scripted
  answer: assert on the clause IDs a test expects, not only
  on the kind.
  The compare test's `data-cited` count depends on stub ranking; if the cited clause
  is not in the hybrid top three, assert on the row count only and note it.
  Expected: 6 passed. Add stub-script entries when a flow needs one that is missing.
- [x] **Step 4: Write the screenshot spec and scripts.** With `E2E_LIVE=1` and the
  live stack, the spec walks the same flows at 1280×800 and saves
  `docs/img/ask-answer.png`, `clarify.png`, `date-clarify.png`, `source-drawer.png`,
  `compare.png` and `personal-record.png`. The scripts start nothing; they check that
  `/api/health/ready` answers and that the model is not `stub`, then run the spec.
- [x] **Step 5: Run the live flows on the owner's machine.** Start the live stack and
  run `./scripts/screenshots.ps1`. Also run `flows.spec.ts` once against the live
  stack and record which of the six pass with the real model; a failure here is an
  evaluation finding, not a reason to change the test.
- [x] **Step 6: Extend CI.** Job `web`: `npm ci`, unit tests, `ng build`. Job `e2e`:
  the stub stack of Step 3 with the same environment (including `RETRIEVAL_METHOD=hybrid`
  and `VERSION_TRIGGER_RANK=4`; the existing `compose` job keeps `bm25`), ingest, Playwright with the Chromium browser, traces
  uploaded as artifacts on failure.
- [x] **Step 7: Write `docs/results/M4-ui.md`.** The six screenshots with one line
  each, the stub-mode test output, the live-mode result of Step 5, model and commit.
  Update the README Status row for M4.
- [x] **Step 8: Commit.** `git commit -m "feat(web): container, browser tests and scripted screenshots"`

---

### Task 7: Owner read-through of the Angular code (O8)

The owner uses Next.js daily and is new to Angular. He must be able to explain every
part of the UI code himself before the project lists Angular as something it shows.

**Files:**
- Create: `docs/angular-notes.md`

- [x] **Step 1: Prepare the reading guide.** In `docs/angular-notes.md`, one short
  section per concept, each pointing at the file and symbol in `web/src/app/` where
  this project uses it, with the React or Next.js equivalent in one line:
  standalone components and the application bootstrap; signals and computed state
  (`AskStore`); dependency injection and injectable services (`HandbookApi`);
  Reactive Forms and validators (`AskForm`); `HttpClient`, Observables and error
  mapping; change detection and why signals matter for it; component inputs and
  outputs (`SourceDrawer`); the test setup (`TestBed`, `provideHttpClientTesting`).
  End with eight questions an Angular reviewer could ask about this code.
- [x] **Step 2: Owner (O8).** Kubilay reads the guide next to the code and answers the
  eight questions in his own words, aloud or in writing. Where he cannot, the guide
  is improved, not the claim. Until this step is done, `docs/claims.md` lists
  Angular under "Not claimed".
- [x] **Step 3: Commit.** `git commit -m "docs: add Angular reading guide for the owner"`
