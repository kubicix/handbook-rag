import { ChangeDetectionStrategy, Component, computed, inject } from '@angular/core';
import { AskStore } from '../ask/ask-store';

// Pipeline stages in the order they run; keys outside this list are not shown.
const STAGES = ['retrieve', 'version', 'generate', 'validate', 'total'] as const;

@Component({
  selector: 'app-run-footer',
  changeDetection: ChangeDetectionStrategy.OnPush,
  template: `
    @if (store.response(); as r) {
      <footer class="run-footer" aria-label="Run details">
        <dl class="timings">
          @for (t of timings(); track t.stage) {
            <div data-testid="timing" [attr.data-stage]="t.stage">
              <dt>{{ t.stage }}</dt>
              <dd>{{ t.ms }} ms</dd>
            </div>
          }
        </dl>
        <dl class="run-meta">
          <div>
            <dt>Model</dt>
            <dd data-testid="footer-model">{{ r.model }}</dd>
          </div>
          <div>
            <dt>Prompt</dt>
            <dd data-testid="footer-prompt">{{ r.prompt_version }}</dd>
          </div>
          <div>
            <dt>Trace</dt>
            <dd data-testid="footer-trace">{{ r.trace_id ?? '—' }}</dd>
          </div>
        </dl>
      </footer>
    }
  `,
})
export class RunFooter {
  protected readonly store = inject(AskStore);

  protected readonly timings = computed(() => {
    const ms = this.store.response()?.timings_ms ?? {};
    return STAGES.filter(stage => stage in ms).map(stage => ({ stage, ms: Math.round(ms[stage]) }));
  });
}
