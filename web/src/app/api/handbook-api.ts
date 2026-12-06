import { HttpClient, HttpErrorResponse, HttpParams } from '@angular/common/http';
import { Injectable, inject } from '@angular/core';
import { Observable, catchError, throwError } from 'rxjs';
import {
  ApiError,
  AskRequest,
  AskResponse,
  ClauseView,
  CollectionInfo,
  CompareRequest,
  CompareResponse,
} from './models';

function toApiError(e: HttpErrorResponse): ApiError {
  if (e.status === 0) {
    return { status: 0, code: 'network', detail: 'The API could not be reached.', retryAfter: null };
  }
  const body = e.error as { code?: unknown; detail?: unknown } | null;
  const retry = Number(e.headers?.get('Retry-After'));
  return {
    status: e.status,
    code: typeof body?.code === 'string' ? body.code : `http_${e.status}`,
    detail: typeof body?.detail === 'string' ? body.detail : e.statusText,
    retryAfter: e.headers?.get('Retry-After') !== null && Number.isFinite(retry) ? retry : null,
  };
}

@Injectable({ providedIn: 'root' })
export class HandbookApi {
  private readonly http = inject(HttpClient);

  collections(): Observable<CollectionInfo[]> {
    return this.mapError(this.http.get<CollectionInfo[]>('/api/collections'));
  }

  ask(req: AskRequest): Observable<AskResponse> {
    return this.mapError(this.http.post<AskResponse>('/api/ask', req));
  }

  compare(req: CompareRequest): Observable<CompareResponse> {
    return this.mapError(this.http.post<CompareResponse>('/api/search/compare', req));
  }

  clause(collectionId: string, clauseId: string, lang?: 'tr' | 'en'): Observable<ClauseView> {
    const path = clauseId.split('/').map(encodeURIComponent).join('/');
    const params = lang ? new HttpParams().set('lang', lang) : undefined;
    return this.mapError(
      this.http.get<ClauseView>(`/api/clauses/${encodeURIComponent(collectionId)}/${path}`, { params }),
    );
  }

  private mapError<T>(source: Observable<T>): Observable<T> {
    return source.pipe(catchError((e: HttpErrorResponse) => throwError(() => toApiError(e))));
  }
}
