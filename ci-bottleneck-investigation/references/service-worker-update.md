# Service Worker update diagnosis

Read this when a browser CI step waits for a new Service Worker to take control.

## Capture the lifecycle

- Time `registration.update()` start and settlement, `updatefound`, the new worker's `installing` and `installed` states, `skipWaiting()` settlement, `waiting`, `activating`, `controllerchange`, and `activated`. Update-promise fulfillment and controller takeover are different events.
- Observe both old and new workers. Test-only worker instrumentation can record event type, message type, handler return, and the settlement of `waitUntil()` and `respondWith()` promises. Record network starts, completions, failures, and page errors as separate evidence.
- On Chromium, a page-target CDP session such as Playwright's `context.new_cdp_session(page)` can enable the `ServiceWorker` domain and collect `workerVersionUpdated`, registration updates, and reported errors. A browser-level session may not expose that domain. CDP version snapshots help show when the old worker stops, but they do not identify every in-flight browser request.

## Test the cause

Inspect page code that automatically calls `register()`, `update()`, or `postMessage()` during the fixture's navigation. A test that resumes at `DOMContentLoaded` may overlap those page operations with its explicit update. Measure whether waiting for `load`, a short delay, or observable page-update settlement changes takeover time. If instrumenting native page methods, preserve their original return values and record both fulfillment and rejection.

Run the comparison against the same built artifact. Keep normal page messages and the takeover assertion in the final check. If suppressing a message removes the delay, treat it as a diagnostic result; determine whether waiting for the page operation provides the same improvement without changing product behavior.

A worker event whose JavaScript handler returned quickly can still coincide with a long browser-side activation wait. A delay close to five minutes is a lead for browser request deadlines, not proof of which internal request timed out. State that limit unless a trace or protocol record identifies the request directly.
