# Browser probe pitfalls observed during Site cutover

These are diagnostic patterns, not universal selectors or semantics. Inspect the
current emitted HTML, runtime DOM, repository checker and browser configuration
before adapting a probe. Do not copy historical SHAs, domains, cache names, timeouts
or paths from session artifacts into a new release's acceptance contract.

## Generated URL versus reader navigation URL

A canonical link in static HTML can be rewritten by the runtime to a relative URL
with an audience parameter. Read both `get_attribute('href')` and the resolved DOM
property (`element.href`). For an English canonical destination, verify the expected
scheme, host and path. Validate semantically relevant query parameters separately;
do not universally discard query strings. Check canonical metadata independently
against its clean canonical URL contract.

When navigation intentionally preserves audience state, a `wait_for_url` predicate
on the expected destination path plus the origin check avoids falsely rejecting the
correct route. Observe the actual URL transformation before changing an assertion.
Never accept an arbitrary host or path merely because a link has `hreflang="en"`.

## Source-viewer iframe readiness

After clicking a file, `frame.locator('body').inner_text()` can immediately return
the previous body or placeholder. Await a specific expected source identity or
file heading with a bounded retrying assertion before reading the body. Then check
selected filename and immutable provider revision. Waiting for “some body text” or
adding a fixed sleep does not prove that the selected source loaded.

## Mobile search and Shadow DOM

A desktop search button can exist but be hidden on mobile. Inspect the visible
header trigger; in the observed Zensical UI it was a label associated with the
search toggle. Activate the actual mobile control, then wait for the Shadow DOM
combobox to be actionable and a result to appear.

An attached combobox, nonempty bounding box or computed `visibility: visible` does
not establish usability: an ancestor can have zero opacity or disabled pointer
events. Capture the relevant ancestor state when the action fails. Do not force a
click, fill a hidden control, switch viewport solely to hide a mobile defect, or
reuse a desktop helper without checking its viewport preconditions.

## Local browser availability

Playwright installed in a venv does not imply that `channel="chrome"` exists on the
host. An ARM workstation may have system Chromium while CI has Google Chrome.
Resolve the available executable and record the distinction. A local diagnostic
launcher may explicitly select Chromium without changing the production checker.
Do not count it as identical-browser CI evidence or install an unsupported binary
merely to imitate an executable path.

## PWA and translation state are independent

For offline acceptance, establish Service Worker control and confirm the target
page is cached using the application's real cache-key rules before disabling the
network. Keep one context across the online-to-offline transition. Await the
required warning/content after reload; DOM left over from an online load is not
proof of offline delivery. Re-enable networking for subsequent probes.

Translation status comes from the publication model; deployed-document/cache
freshness comes from the runtime model. Verify stale warnings persist independently
of worker updates. Do not infer translation freshness from deployment timestamps.
Exercise current and missing controls too: no stale warning for current content,
no fabricated route for missing content. Preserve malformed-state failures.

## Upgrade an already-controlled PWA, not only a fresh browser

Serve the previous committed shell on a loopback origin, wait for its worker to
control the page, then switch that same origin to the candidate files. Verify
the first online navigation loads the new UI while the old worker may still be
controlling it. For cache-first assets, a changed cache name alone is insufficient:
version CSS/JS URLs in the new HTML and the new worker's allowlist together so
the old worker cannot supply stale code under unchanged URLs.

Before the offline probe, establish all of these actual states:

- the expected new shell cache exists and the obsolete shell cache is removed;
- the newly added page and its required assets are in the new cache;
- the active registration has reached `activated` and controls the current page.

Cache deletion can occur inside the activation handler before `clients.claim()`
finishes. `navigator.serviceWorker.ready` alone may describe the old active
worker. Only after the replacement controls the page should the test disable
networking and navigate to a page that did not exist in the previous shell.

For a PWA with a live API, inspect cache entries after exercising real requests.
Keep API responses and user input outside the public-shell allowlist unless the
product explicitly defines another policy. Offline UI should distinguish an
available guide/editor from unavailable live data or calculation, and should
not relabel old results as current. Separate timestamps for static exports,
service observations and live queries; they need not describe the same state.

## Await asynchronous predicates before accepting readiness

Do not assume a polling helper awaits a predicate's Promise before testing its
truthiness. In the observed Playwright 1.64.1 installation,
`wait_for_function('async () => false')` returned a handle resolving to false
instead of timing out; the equivalent synchronous false predicate timed out.
This allowed a cache-replacement test to advance while the old cache remained.
Verify the semantics of the installed runner rather than extending its timeout.

For checks involving `caches.keys()` or service-worker registrations, use a
bounded async loop inside an awaited `page.evaluate`, or poll from the test host
and await each evaluated boolean. For example, the page-side loop should await
cache/registration reads, test their resolved values, delay briefly on false,
and throw on its deadline. A returned Promise object or a completed helper call
is not itself proof of readiness. Confirm both a permanently-false case and a
successful transition when changing the waiting helper.

## Distinguish the network vantage point

Local preview, public HTTPS requested from the server host, an independent
external client and a connected MCP call establish different facts. Record
which ran. An external fetch tool's unavailable result does not establish the
site's HTTP status or prove a source-filtering defect. Likewise, a host-origin
HTTPS success alone does not prove access from arbitrary external addresses.

## Diagnose a failing probe without weakening acceptance

Classify the earliest mismatch: wrong deployed identity, wrong emitted artifact,
runtime defect, asynchronous observation, selector/viewport mismatch, or local
browser environment. Save observed values/traceback before rerunning. Correct a
probe only after identifying the intended behavior it still proves; a timeout or
failed assertion alone is not evidence that the test is too strict.

<!-- Copyright (c) 2026 佐々木隆志 (Takashi Sasaki) <takashi316@gmail.com> (https://x.com/TakashiSasaki) -->
