---
name: filtered-search-aria-lifecycle
description: Review or repair filtered search keyboard and ARIA state when results are hidden, reordered, replaced, or refreshed; use for real browser behavior involving aria-activedescendant, result IDs, and selection lifecycle.
---

# Filtered Search Aria Lifecycle

Use this skill when a search UI filters or reorders results while keyboard navigation, `aria-activedescendant`, visible selection, or native search-engine behavior must remain correct. It is for implementation and qualification work in an existing search controller; it does not authorize a second search implementation or a change to the product's audience/URL semantics.

## Establish the existing ownership

- Find the current search controller, result rendering path, filter state, and native/unfiltered fallback. Reuse those paths; do not infer audience from URL prefixes or create a parallel resolver.
- Identify which result nodes can be hidden, removed, cloned, reordered, or refreshed by the engine, a filter, an audience event, localization, or a `MutationObserver`.
- Keep canonical result URLs, badges, history, context parameters, and native behavior outside the identity repair unless the current contract explicitly changes them.

## Preserve identity invariants

Assign result identity from the complete result collection, not from the index of the currently visible filtered subset. The implementation may use a stable node association, an immutable result key, or another collision-free identity, but it must establish all of these:

- every relevant result ID is unique across hidden and visible results;
- the active descendant resolves to exactly one element;
- when present, it references a currently visible, keyboard-eligible hit;
- ArrowUp/ArrowDown use the current visible order, and Enter activates that same node/URL;
- a filter, audience, input, or result refresh reconciles or clears stale selection and `aria-activedescendant`;
- replacement nodes and in-place URL changes cannot inherit an invalid selection accidentally;
- cancelled/default-prevented events preserve the established cancellation boundary and do not fall through to a native handler unexpectedly.

Do not rely on a DOM ID that is regenerated from a filtered-array index. If the implementation mutates IDs or selection attributes, guard observer-driven refreshes against observing its own writes.

## Reproduce before fixing

Use a real assembled page and a result set with different ordering and sizes for the relevant filters. Exercise a transition such as:

`All → Use → Maintain → All → Use`

Select a hit before it becomes hidden, then inspect the full search DOM (including hidden nodes), the visible hit set, the selected styling, and `aria-activedescendant` after every transition. A useful negative control is the old index-based implementation: it should reproduce duplicate IDs or stale selection for the reason under investigation.

Close the nearby lifecycle cases in the same bounded pass:

- repeated filter and audience changes;
- engine result replacement, delayed refresh, and observer-driven clone replacement;
- in-place `href`/hash changes;
- localized and Japanese result sets;
- empty results and a disappearing formerly active result;
- search-history or native-unfiltered paths where they are intentionally separate.

## Test the shipped behavior

Prefer the repository's existing browser/search qualification machinery and the same page/browser/artifact used by the assembled suite. Assertions should inspect behavior, not source text:

1. Render results and select a visible hit with the keyboard.
2. Change the filter or semantic audience context and wait for the controller's settled state.
3. Assert global ID uniqueness, visible-hit uniqueness, exact active-descendant resolution, visibility, current-set membership, and compatible selection styling.
4. Assert Arrow order and that Enter activates the URL represented by the active descendant.
5. Exercise cancellation, mutations, result refresh, locale, and empty-state behavior.

Keep focused checks cheap, then run the existing assembled browser suite against the exact built artifact. Do not replace behavioral coverage with regular expressions or a second browser framework. If the build publishes an artifact, bind browser evidence to its immutable artifact digest and record the source/provider provenance used to assemble it.

## Handoff evidence

Report the exact candidate head, comparison base, changed ownership, focused and assembled test results, and any sibling cases intentionally left to existing native behavior. If this work sits in a stacked PR, keep the implementation fix on the owning member and put regression/assembled qualification on the qualification member; restack downstream members without copying the implementation diff. Rebind CI and review evidence after every head change, and preserve the original review finding as the immutable source while recording a concise current-head closure.

This skill complements, rather than replaces, repository-specific stacked-PR, exact-head, review, accessibility, and merge-gate policies. It does not authorize merge or deployment.
