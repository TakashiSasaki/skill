---
name: github-gist-publication
description: Prepare, publish, or update GitHub Gist documents that include images, and verify rendering, visibility, and social-card metadata. Use for Gist document workflows, not general GitHub repository documentation.
---

# GitHub Gist publication

Honor the requested Gist, visibility, images, presentation, and exclusions. Distinguish preparing content, creating a secret Gist, making it public, and updating an existing Gist; don't infer authorization for public visibility from an ordinary draft request. A secret Gist is unlisted, not private: anyone with its URL can read it. A public Gist cannot be converted back to secret according to GitHub's current documentation. Confirm actual visibility after any change.

## Prepare and publish

- The user prefers new Gists to be created as secret first, even when publication is intended. Prepare and verify the content and images in that Gist, then change it to public only when the user has authorized publication. If publication was already requested, proceed without asking again. Report the resulting visibility. A deliberate new instruction from the user takes precedence.
- Secret-to-public is supported by GitHub, while public-to-secret is not. Treat secret as an unlisted review state, not access control.

- Preserve supplied images and their provenance. Check both text and screenshots against explicit publication exclusions; if an image conflicts with an exclusion, resolve it before including it. Do not assume that excluding a term from the latest text removes it from prior Git history. Do not add an author or copyright notice without the user's requested attribution convention.
- For an existing Gist, inspect the remote files, visibility, and changes; fetch and compare the current remote head before editing. Preserve unrelated work. Keep any local draft and the published document synchronized when the user is using both.
- Gists are Git repositories, but GitHub rejected pushes containing subdirectories in the observed workflow. Keep files flat at the root. Use a filename that sorts before image files, such as `00-document.md` and `01-image.png`, if the article should appear first. Verify the actual rendered order instead of assuming it.
- `gh gist create` can create an initial text document. For image binaries, clone the resulting Gist, add images at its root, commit, and push. If HTTPS Git credentials are not configured but `gh` is authenticated, `git -c credential.helper='!gh auth git-credential' push` can use the configured credentials without printing a token. Inspect failures before retrying; do not create duplicate Gists to mask an error.
- To embed images reliably, use their `https://gist.githubusercontent.com/<owner>/<gist-id>/raw/<filename>` URLs in the Gist document; local drafts may use local relative paths. Verify each URL returns the expected image type and content. When presenting a Gist, link to the existing Gist and retain its URL unless the user asks otherwise.
- Plain Markdown image syntax does not set width. When the user asks for a display size, use `<img src="..." alt="..." width="300">` with the requested width and omit height to preserve aspect ratio. If the user requests indentation and accepts a quote bar, prefix the image line with `>`; verify Gist's rendered HTML. Do not impose a particular size, quote bar, or layout without user direction. Inline screenshots and the Gist's separate image file entries are distinct; inspect both when presentation matters.

## Visibility and verification

- Inspect `gh api gists/<id> --jq '{public,html_url}'` before and after publishing. On 2026-11-10, `PATCH` with `public=true` returned success but left `public: false`; the CLI/API attempt alone did not publish. Do not report success from the HTTP status: read back the state. GitHub's documented UI offers editing a secret Gist to make it public; CLI/API support may change, so check current capabilities rather than assuming this attempt will always fail.
- If an existing Gist cannot be made public with available tools, report the observed state and provide the documented UI path. Do not silently create a new public Gist: that changes its URL, history, and image links. If the user authorizes a replacement, update image URLs and verify the new artifact.
- Check the rendered Gist, not just committed Markdown: article first if required, expected image count, actual rendered dimensions/quote blocks when relevant, and working image URLs. Verify external readback after push and report the actual visibility. For X/Twitter previews inspect `twitter:card`, `twitter:image`, and `og:image` in the live page; report the image selected by current metadata, not an assumed selection rule, and distinguish metadata from X's cached rendering.

References: [GitHub Gist documentation](https://docs.github.com/en/get-started/writing-on-github/editing-and-sharing-content-with-gists/creating-gists), [Gist REST API](https://docs.github.com/en/rest/gists/gists), [GitHub Markdown syntax](https://docs.github.com/en/get-started/writing-on-github/getting-started-with-writing-and-formatting-on-github/basic-writing-and-formatting-syntax).
