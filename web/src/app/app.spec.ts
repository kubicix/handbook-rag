import { provideHttpClient } from '@angular/common/http';
import { HttpTestingController, provideHttpClientTesting } from '@angular/common/http/testing';
import { TestBed } from '@angular/core/testing';
import { collections } from './api/testing';
import { App } from './app';

describe('App', () => {
  beforeEach(async () => {
    await TestBed.configureTestingModule({
      imports: [App],
      providers: [provideHttpClient(), provideHttpClientTesting()],
    }).compileComponents();
  });

  it('loads the collections and renders the ask form', async () => {
    const fixture = TestBed.createComponent(App);
    await fixture.whenStable();
    TestBed.inject(HttpTestingController).expectOne('/api/collections').flush(collections());
    await fixture.whenStable();
    const el = fixture.nativeElement as HTMLElement;
    expect(el.querySelector('[data-testid="question-input"]')).not.toBeNull();
    expect((el.querySelector('[data-testid="collection-select"]') as HTMLSelectElement).value).toBe('ornek-sirket');
    expect(el.querySelectorAll('[data-testid="sample-chip"]').length).toBe(8);
  });
});
