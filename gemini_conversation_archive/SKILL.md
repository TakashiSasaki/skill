# Archive Gemini Conversations to Google Docs

Use this when the user asks you to clear out finished Gemini conversations by saving each one as a Google Doc. Work in the browser the user named, verify every document before reporting it, and never delete a conversation while archiving.

## Archive one finished conversation

- Work in the browser the user named for the session, signed in to the account the user named, and keep every step in that same browser. When the user shares the tab from their own PC, work in that shared tab. When the user asks to continue in the cloud browser, work there instead.

- When you document a conversation, read the first turn first and check that the response is not an error, such as text saying the article content could not be fetched. When the first response is an error, check whether a later turn recovered the content before you decide.

- Send the archiving prompt in the same conversation, mentioning the archiver skill @conversation-gdoc-archiver and the Google Docs connector @Google Docs together, since the skill alone can produce an HTML converted document with links left as plain text.

- Add the @webmux mention whenever fetching or re-verifying external information would help the document, not only when the conversation turns on an X post or a paywalled article, so Gemini can fetch the source through it.

- Drop a path that fails with PERMISSION_DENIED from a Webmux batch fetch and ask Gemini to fetch the remaining sources one by one.

- Keep the prompt general and in Japanese, asking for a document that preserves the information even after the conversation is deleted, and let Gemini decide what the document holds.

- After archiving, check whether the conversation contains Canvas documents. A Canvas file does not become a Google Doc on its own. Export each one to Google Docs with the canvas's Export → Drive function, and verify the new document's title and URL. Exported titles may carry a `.md` suffix.

- YouTube video conversations: enable @webmux and @Google Docs when documenting.

- If a conversation already shows signs of having been documented once (an archiving turn already exists in the conversation), treat the documentation as done. For safety, read back the information in the document and supplement it if the content is insufficient. Do not create a duplicate document. When asked to read back and supplement, Gemini updates the same document in place for the burnt-motor video conversation, rather than creating a V2 copy.

- When one conversation spans many topics (a long investigation with several threads), first ask Gemini to list the topics discussed in the conversation, then have it create one document per topic, instead of a single document for the whole conversation. These conversations are documented manually by the user, not by the automatic run. Leave them out of the automatic queue.

- Send the archiving instruction with Helium, not Neon (user, 2026-12-26). In chat mode Auto is fine, since Auto is almost always Helium there; in task mode specify Helium explicitly. Helium is sufficient in practice. Note: on 2026-12-25 Auto/Helium could not use the document agent and writes failed with "out of capacity" or "FILTER_REASON_UNAVAILABLE_IN_CURRENT_MODEL" — if the write fails again, stop and report it instead of switching to Neon on your own.

- Check the usage meter on the usage page before sending each archiving instruction. When usage reaches 90%, stop and wait until the reset time the usage page shows; do not send the archiving instruction in Auto or Helium while you wait. After the reset, confirm usage is below 90% and the Limit reached display is gone before you send again in Helium in task mode or Auto in chat mode.

- When the document write fails with "out of capacity" or "FILTER_REASON_UNAVAILABLE_IN_CURRENT_MODEL" on Auto or Helium, do not switch to Neon. Stop and report the failure, what remains, and the reset time shown in the UI.

- A retry that writes into the already-created empty document works, so verify the content landed before marking 🗑️. That empty document must be one Gemini itself created.

- If the Drive file creation tool fails to expand (not_found), ask Gemini to create the document directly on its linked Google Drive.

- Do not create an empty document in the browser and share its URL in the chat, since Gemini cannot find it (WORKSPACE_DRIVE_FILE_NOT_FOUND).

- If Gemini's Google Docs connection stalls at "Connecting to Google Docs/Drive" for minutes, stop the response, close the document preview, reload the page, and re-send. AGPL completed on the third send and OpenEvals on the fourth.

- Do not rely on switching an existing conversation's model setting to Helium, since it reverts to Auto when reopened.

- Do not chase a paywalled part, and record what could not be fetched as missing instead of filling it in by guesswork.

- Follow a Gemini proposal that adds content or information to the document, such as fetching the original article, verifying URLs, filling gaps in the document, adding further content, adding research based content, or checking the document for missing parts.

- After Gemini completes additional research or a supplementation, verify the addition is actually in the document. If it is not reflected, explicitly tell Gemini to update the document at the end, wait for the response, and verify again. Without that explicit instruction, additions sometimes don't get saved to the document.

- When you follow a Yes button proposal, expect Gemini to update the same document in place in most cases. When it cannot edit the original in place, it creates a new V2 copy instead, such as when the model reverted to Auto after a Redo or the quota ran out during the supplement. Take the document URL from the link href in the response, open whichever document it links, verify the addition is there, and report that document as the current archive.

- Leave a proposal that only adjusts decoration or formatting alone, and leave any other Yes button offer alone unless the user accepts it.

- Check Drive first when a prompt says to update an earlier document, since Gemini creates a new document when no earlier one exists.

- Rename a vague title into a clear one that names the topic only when you read the body, keeping the new title within about 50 characters.

- Put 🗑️ at the start of the title for every finished conversation you document.

- When the conversation contains a user-uploaded image, add 🖼️ right after 🗑️ in the title (for example, 🗑️🖼️ ...). When it contains a user-uploaded file, add 📎 right after 🗑️ (for example, 🗑️📎 ...). When it contains both, add both (🗑️🖼️📎 ...). This marks user-provided images and files only, not images Gemini generated or images inside linked articles or videos (user, 2026-12-29). Check for them from the thumbnails and file chips shown in the conversation, and from what Gemini itself reports about attachments.

- After documenting a conversation, pin it as well (sidebar menu → Pin), so the user can visually check finished conversations with priority (user, 2026-12-26).

- Never delete a conversation as part of archiving, since deleting is the user's job.

- Confirm each rename in the sidebar list before moving to the next conversation.

## Use Export to Docs for a 1-turn conversation

- For a 1-turn conversation whose first reply is complete, use the three dot menu on the response itself inside the conversation body, and choose Export to Docs from that menu.

- Wait for the New document created notice before moving on, and do not click Open Docs unless you need to verify the document.

## Verify every document before reporting it

- Take a document URL only from the href of the link in the response, and never guess, complete or reconstruct one.

- Open the document in Drive and match its title against the conversation before reporting the URL to the user.

- Find a document by title search in Drive when no link href is available, and say the URL is unverified until that check passes.

- Report the title together with the URL, so a wrong URL can be spotted from the title.

- Count the turns in the created document against the conversation, and flag any turn that has no matching turn in the conversation.

- Scroll through the whole conversation to load every turn before you count turns, since the conversation view shows only a few turns at a time and a count taken from the visible part can be wrong. This was seen on 2026-12-28 with the ICC conversation, where a misread count led to a fictitious turn deletion instruction that had to be retracted at once.

- Never send Gemini an instruction to delete or correct turns based on a count taken from the visible part of the conversation alone.

- When a document summary states a turn count that disagrees with the loaded conversation, flag the mismatch and verify it by scrolling and opening the document, instead of telling Gemini to remove turns.

- When Gemini's read-back of a document shows `**` around table headers, open the document directly before concluding the asterisks are really there: the read-back renders bold as `**` in Markdown conversion, while the document itself may already show the headers correctly in bold (seen 2026-12-26 with the in-house SE story document).

- Treat a Yes button proposal that was never followed as not a turn, and report invented turns to the user instead of fixing them silently.

- Record missing images, flattened formulas and links shown as plain text as gaps in the document, and say which parts are affected.

## Decide what to skip

- Judge from the title alone when the title settles whether a conversation is a finished news or current affairs conversation or open research, and read the body only when the title cannot decide.

- Prioritise conversations about news articles and videos, and about tower mansions, investment, finance, scat-related topics, 2ch topics, and marriage hunting (konkatsu) (user, 2026-12-26; news articles and videos added 2026-12-29).

- Skip a conversation that is still in progress and mark its title with 🔬, so it stays visible as unfinished work.

- Document a completed multi-turn news conversation, and skip a multi-turn deep dive that is still open research.

- Skip a conversation whose title already carries 🗑️ or 🔬, and check the sidebar from the top before starting a batch.

- Continue down the list until the user stops the work, waiting for the usage reset when usage reaches 90% instead of stopping.

- Approve a Drive file creation permission card when it appears.

- Leave a conversation whose Gemini response is empty, showing only Finished thinking, without a 🗑️ mark until it is documented, since 🗑️ means documented and awaiting deletion. Re-send its original prompt once after the quota resets, and when it stays empty, leave it alone and wait for the quota to recover instead of re-sending it again.

## Work through the logged-in browser

- Work from the browser operator's report of the page, since Muse does not see the page DOM directly.

- The conversation list may not sync across Gemini tabs; reload the page before reading the sidebar list and re-check after changes (user, 2026-12-26).

- Say plainly which conversations are confirmed finished and which are unknown when a browser task stops halfway, instead of guessing.

- Keep each browser report small and verify one batch before starting the next, since a long report can lose detail on the way back.

- Report progress every 5 conversations, with the conversation title, the conversation URL, the document title, the document URL, whether 🗑️ was added, and the gaps, and list skipped conversations with their reasons.

- A Limit reached notice at the bottom of the screen does not by itself mean stop — check the usage meter; the 90% rule is what decides whether to pause.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Websites

- [Gemini](https://gemini.google.com/) for the conversations themselves. Carry the conversation title and the exact step into `browser.browse`, and verify the rename and the created document in the report that comes back.

- [Google Drive](https://drive.google.com/) for finding a created document by title and opening it to match the title before reporting its URL.

## Alternatives for better results

- Read the archiver skill's own instructions before writing an archiving prompt, and trim anything the skill already covers, so the prompt stays short.

- Ask the user which conversations to prioritise when the sidebar holds a mix of finished news conversations and open research, instead of working through the whole list in order.

- Write new findings to the Mnemosyne shared memory under the workflow key for Gemini conversation documentation, so other agents can follow the same method.

## References

- `~/memory/topics/gemini-conversation-docs.md` holds the full procedure and the per-conversation archive list with Doc URLs and gaps. Open it with `muse.read` when resuming the work or checking whether a conversation was already documented.

- `~/workspace/goals/gemini-google/files/handover-2026-12-24.md` holds the handover for the next agent, with the settled rules and the standard archiving prompt. Open it with `muse.read` when taking over the work.

- `~/workspace/goals/gemini-google/files/session-report-2026-12-24.md` holds the session report with per-batch results, updated through the 2026-12-26 batches. Batches after that date live in the archive file below. Open it with `muse.read` when checking what a batch did.

- `~/memory/topics/gemini-docs-archive-2026-12-26-28.md` holds every 2026-12-26 to 2026-12-28 archive with its Doc URL, marking and shortcomings. Open it with `muse.read` to find a specific archive or verify a Doc URL.

- The Mnemosyne shared key `workflow:gemini:conversation-docs-2026-12-22` holds the shared know-how record for other agents. Read it when taking over from another agent or recording a new rule.
