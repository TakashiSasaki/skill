# Flight Tracking State File Updates

Use this when a flight-tracking run updates the trip state file. It corrects the base skill, which tells a run to keep the state current on every write but gives no method for the write.

## Update flight.json without a failed edit

- Read `flight.json` fresh at the start of the run, and copy `old_text` verbatim from that read when you use `muse.edit`, and never retype a date, a time or any other value from memory into `old_text`.

- When you change several fields at once, rewrite the whole file with `muse.write` from the fresh read instead of making several small edits.

- Validate the file with `python3 -m json.tool` on its path after you write it, before you finish the run.

- When an edit fails because `old_text` does not match, re-read the file and copy the current text before you retry, and never retry the same `old_text` again.

- Write this update method into the status job body when you create or rewrite the job, since the cron worker sees neither this skill nor the conversation.

## Available connectors

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Alternatives for better results

- Update a single field by key with a short script that loads the JSON, sets the key and writes it back, when re-reading and retrying the edit still fails.
