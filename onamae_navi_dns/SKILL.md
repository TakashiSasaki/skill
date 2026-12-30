# Manage moukaeritai.work DNS in onamae.com Navi

Use this when the user asks you to read the DNS records for moukaeritai.work or to add a record to it in onamae.com Navi. Work only in the browser the user named for the job, change nothing the user did not ask for, and verify every change by re-reading the full record list.

## Read the full record list

- Sign in to Navi with the saved login in the browser the user named, and work in that same browser for the whole job.

- If sign-in fails, stop at once and report the failure to the user, and do not retry.

- Open the DNS settings input page for moukaeritai.work and scroll to the end of the list, so you read every record with its host, type, TTL, value and priority.

- Count the records by type and record the total, since the count is how you check an addition later.

- Do not verify records with dig from this VM, since dig there returns values that differ from the registered records.

- Compare the list with the latest snapshot in the goal hidden files, and save a new snapshot only when something changed.

- When nothing changed, add the last checked date and time to the top of the latest snapshot instead of saving a new one.

- When nothing changed on a weekly check, stay silent in the chat, since the user asked for a report only when something changed.

## Add a CNAME record

- Add a record only when the user asked for that host and that target, and change nothing else in the list.

- Check the host is not already listed before you add it.

- Enter the hostname first, then switch the record type to CNAME.

- Check the hostname field again after switching the type, since switching sometimes clears it and the form shows that no input was entered. Re-enter the hostname when the field is empty, and do not submit the form while it is empty.

- Enter the TTL and the target exactly as the user gave them, and check them on the confirmation screen before you submit.

- Decline any upsell popup, such as the Whois information service offer, by choosing not to register for it.

- Read the completion screen and confirm it says the procedure was accepted, then reload the record list and check the total count rose by one, the CNAME count rose by one, and the new record shows as valid.

- If any step fails or cannot be confirmed, report what was confirmed and what was not, and do not report the record as added.

## Record a change

- When the list changed, save the new list as a dated snapshot in the goal hidden files before you report it.

- Update the Mnemosyne canonical record `infra_network:dns_moukaeritai_work` under policy `infra:schema:dns_zone v1.0`, using the Mnemosyne connector for the call.

- Leave the shared key `dns:moukaeritai.work:records` unchanged, since it now points at the canonical record rather than holding the list itself.

- Treat the write as verified only when the server answers that it stored the update, and treat a failed read-back as unverified rather than as a failed write, since the connection sometimes drops on reads. Retry with a small read before you conclude anything about the stored record.

- Report an addition with the host, the type, the TTL, the target, and the record counts before and after.

## Available connectors

- [Mnemosyne](~/workspace/custom-connectors/custom.mnemosyne/CONNECTOR.md) for updating the canonical DNS record after the list changes.

- Use `muse.connector_search` to find other connectors and `muse.skill_search` to find related skills.

- If nothing here fits, look on the web for a maintained API or MCP server and set it up with [Custom Connectors and MCPs](/opt/muse/skills/custom-connector-setup/SKILL.md), or build a custom connector.

## Websites

- [onamae.com Navi DNS settings](https://navi.onamae.com/domain/setting/dns/control/input) for reading the record list and adding a record. Carry the domain, the host, the type, the TTL and the target into `browser.browse`, and verify the record in the reloaded list in the report that comes back.

## Alternatives for better results

- Ask the user which browser to use when the job could disturb work on their own PC, since the weekly check runs best on the second PC while they work on the first.

## References

- `~/workspace/goals/moukaeritai-work-dns/hidden_files/` holds the dated snapshots of the full record list. Open it with `muse.read` when comparing the current list with the last one.

- `~/workspace/goals/moukaeritai-work-dns/crons/weekly/moukaeritai-dns-weekly__weekly@Mon-09:09:28_user_current.md` holds the weekly fetch job with its schedule and its rule to stay silent when nothing changed. Open it with `muse.read` when checking the schedule. Its Mnemosyne step still names the old shared-key update, so follow the canonical method in this skill instead.
