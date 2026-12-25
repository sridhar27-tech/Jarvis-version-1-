# JARVIS v2.1.0 API Reference

## Streaming
- `POST /chat/stream` — Streams assistant tokens over Server-Sent Events (`text/event-stream`).
- `WS /ws/{client_id}` — Bidirectional WebSocket for real-time chat and ping/pong.

## Plugins & Scheduler
- `GET /api/plugins` — List registered/discovered plugins.
- `POST /api/plugins/reload` — Reload plugins from `backend/plugins/`.
- `POST /api/plugins/{name}/enable` & `POST /api/plugins/{name}/disable`
- `GET /api/scheduler/jobs`, `POST /api/scheduler/jobs`, `POST /api/scheduler/jobs/{id}/pause`, `POST /api/scheduler/jobs/{id}/resume`, `DELETE /api/scheduler/jobs/{id}`

## Observability & Audit
- `GET /api/metrics` — Request counts, error counts, and average endpoint latency.
- `GET /api/health/detailed` — Subsystem health, cache stats, job count, and plugin count.
- `GET /api/audit/logs` — Filtered & paginated security/admin audit events.

## Prompt Library, Export, & GitHub
- `GET /api/prompts`, `POST /api/prompts`, `POST /api/prompts/{id}/render`, `DELETE /api/prompts/{id}`
- `GET /api/export/history?format=json|markdown` & `POST /api/export/import`
- `GET /api/github/status` & `GET /api/github/repo/{owner}/{repo}`
