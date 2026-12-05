"""Tracing with OpenTelemetry and per-stage timings (design section 12).

The tracer comes from a provider this module owns, not from the global one: OpenTelemetry
lets the global provider be set once, and tests need to swap exporters. Until
`setup_telemetry` runs, spans are still created (so `trace_id` is always real) and dropped.
"""

import time
from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, SimpleSpanProcessor, SpanExporter
from opentelemetry.trace import Span, Tracer

from handbook_rag.config import Settings

_RESOURCE = Resource.create({"service.name": "handbook-rag"})
_provider = TracerProvider(resource=_RESOURCE)


def setup_telemetry(settings: Settings, span_exporter: SpanExporter | None = None) -> None:
    """Install a fresh provider: the given exporter, else OTLP over HTTP if configured, else none.

    Safe to call repeatedly; the previous provider is shut down so its spans are flushed.
    """
    global _provider
    provider = TracerProvider(resource=_RESOURCE)
    if span_exporter is not None:
        provider.add_span_processor(SimpleSpanProcessor(span_exporter))
    elif settings.otel_exporter_otlp_endpoint:
        endpoint = settings.otel_exporter_otlp_endpoint.rstrip("/") + "/v1/traces"
        provider.add_span_processor(BatchSpanProcessor(OTLPSpanExporter(endpoint=endpoint)))
    old, _provider = _provider, provider
    old.shutdown()


def get_tracer() -> Tracer:
    return _provider.get_tracer("handbook_rag")


def _clean(attributes: dict[str, Any]) -> dict[str, Any]:
    return {k: v for k, v in attributes.items() if v is not None}


@contextmanager
def stage(name: str, timings: dict[str, float] | None = None, **attributes: Any) -> Iterator[Span]:
    """Open a span `name` and add the elapsed milliseconds to `timings[name]` when given."""
    start = time.perf_counter()
    with get_tracer().start_as_current_span(name, attributes=_clean(attributes)) as span:
        try:
            yield span
        finally:
            if timings is not None:
                elapsed = (time.perf_counter() - start) * 1000
                timings[name] = timings.get(name, 0.0) + elapsed


def set_attributes(span: Span, attributes: dict[str, Any]) -> None:
    """Set span attributes, skipping None values (OpenTelemetry rejects them)."""
    span.set_attributes(_clean(attributes))
