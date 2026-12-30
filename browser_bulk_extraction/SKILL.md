# Bulk Extraction Through a Logged-In Browser

Use this when the user asks you to pull the full text of many items from a site that only a logged-in browser can reach, and to save the result in files. A single long browser report loses text on the way back, so work in small batches and treat nothing as saved until you have read it back from disk.

## Plan the batches

- Build a master list first with one row per item, carrying its row number, title, date shown, URL and identifier when the site shows one.

- Split the work into batches of 5 to 20 items and run one browser task per batch, so a lost report costs one batch and not the whole job.

- Give each batch a numbered folder and a progress file that records the last item verified saved, so a later session can resume from that item without re-reading the ones already saved.

- Record gaps in the progress file when an item from the master list does not appear in the live list, and keep the note with the batch instead of silently dropping the item.

## Keep the full text intact

- Tell the browser task to return the full verbatim text of each item in the batch, with no summary, trimming or rewriting, and to say plainly where a part could not be read.

- Save a batch to files as soon as its report arrives, by splitting the report mechanically with a script, and keep the text unchanged while you split it.

- Read the saved files back and check the item count, the titles and the identifiers against the master list before you tell the user the batch is saved.

- Treat a report that arrives as a summary, or with part of a batch missing, as an unsaved batch. Re-extract those items instead of reporting them saved, and say which items are still missing.

- Ask for one batch per browser task report. When a task returns, start the next batch with a fresh task instead of asking the same task to continue, since follow-up reports from a finished task are the ones that never arrive.

## Report only verified progress

- Keep read and saved as separate counts, since text that was read but not yet saved can still be lost.

- When a batch is overdue, check the task state before you tell the user the work is still moving. A quiet task is not proof of progress.

- When work has stalled, say so plainly with the last verified count and the next item to resume from, then stop and wait for the condition that unblocks it instead of starting the same work again from another browser.

## Stay in the logged-in browser

- Run the extraction only through the browser session that is already signed in to the account the user named, and do not substitute another account when that session cannot be confirmed.

- Do not restart the work from a different browser or a cloud browser when the account cannot sign in there. A fresh sign-in prompt from that browser is a stop, not a step forward, so close it and tell the user the extraction waits for the signed-in browser.

- Try a scripted or automated extraction only after you have verified that the browser in use allows the scripting route you need, such as developer tools or an API. When that route fails, continue by hand in the same browser instead of retrying it in a browser that cannot sign in.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Prefer an official export, API or connector route when one exists, and use the browser only for what that route cannot reach.

- When the user only needs to find or delete a few items, ask whether a searchable list of titles is enough before extracting every full text.

- When the items are long, shrink the batch toward 5 items, since a few long items can fill a report on their own.
