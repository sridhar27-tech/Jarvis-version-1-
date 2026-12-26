# JARVIS v2.2.0 API Reference

## Feature Flags
- `GET /api/flags` — List all feature flags.
- `PUT /api/flags/{name}` — Create or update a flag (`{"enabled": true, "description": "..."}`).
- `DELETE /api/flags/{name}` — Delete a feature flag.

## Webhooks
- `GET /api/webhooks` — List registered webhook subscriptions.
- `POST /api/webhooks` — Register a webhook URL, event list, and optional HMAC secret.
- `DELETE /api/webhooks/{webhook_id}` — Remove a webhook.

## Analytics & Tagging
- `GET /api/analytics/summary` & `POST /api/analytics/reset`
- `POST /api/tags/classify` — Auto-tag conversation text by topic.

## Notifications & Clipboard
- `GET /api/notifications`, `POST /api/notifications`, `POST /api/notifications/{id}/read`, `DELETE /api/notifications`
- `GET /api/clipboard`, `POST /api/clipboard`, `DELETE /api/clipboard`
