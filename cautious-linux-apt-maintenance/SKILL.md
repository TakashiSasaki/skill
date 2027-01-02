---
name: cautious-linux-apt-maintenance
description: >-
  Execute cautious Linux APT maintenance and pre-cutover guardrails: simulate
  upgrades first, audit pending/phased/security updates read-only without
  refreshing indexes, verify active Docker/agent services, preserve local
  configs, take consistent SQLite backups, and verify reboot requirements
  without mutating live data. Use for read-only APT audits or before OS
  patching and service cutovers.
---

# Cautious Linux APT Maintenance & Pre-Cutover Guardrails

Use this skill before performing APT package upgrades, OS maintenance, or
production service cutovers on Linux hosts.

## 1. Preflight (Read-Only)

> **Privilege & Authorization Guardrail**:
> - Antigravity does **not** automatically inject `sudo`. Run all read-only/simulation commands (`apt list --upgradable`, `apt-get -s upgrade`, `apt-mark showhold`, `pro security-status --format json`) **without `sudo`**.
> - Never run mutating APT commands (`apt-get update`, `upgrade`, `full-upgrade`, `install`, `clean`) without explicit user authorization.
> - When authorized to mutate packages, verify non-interactive privilege first (`sudo -n true 2>/dev/null`) so the shell does not hang on a password prompt, then prefix mutating commands with `sudo`.

1. **Check for concurrent package locks** before running any `apt` command:
   ```bash
   fuser /var/lib/dpkg/lock-frontend /var/lib/apt/lists/lock 2>/dev/null || echo "no apt lock"
   ```
2. **Simulate upgrades first**—never run an unsimulated `apt upgrade`:
   ```bash
   apt-get -s upgrade
   ```
   Inspect whether packages will be held back, removed, or trigger kernel/libc
   restarts.
3. **Inventory active workloads & disk headroom**:
   ```bash
   df -h
   docker ps --format "table {{.Names}}\t{{.Status}}" 2>/dev/null || true
   systemctl --user list-units --state=running --no-pager || true
   ```
   Confirm no active jobs or critical containers will be disrupted mid-flight.

### 1.1 Read-Only Pending-Upgrade & Freshness Audit

When auditing pending updates without running `apt-get update`:

1. **Distinguish total candidates, phased/deferred updates, and manual holds**:
   ```bash
   apt list --upgradable 2>/dev/null
   apt-get -s upgrade 2>/dev/null | grep -E "^[0-9]+ upgraded|deferred due to phasing|kept back" -A 5
   apt-mark showhold
   ```
2. **Identify security subset nondestructively**:
   - Filter `apt list --upgradable` for `*-security` origins, and if `pro` is installed, run `pro security-status --format json 2>/dev/null` (no license/network setup).
3. **Check index freshness & caveat staleness**:
   ```bash
   ls -lt --time-style=full-iso /var/lib/apt/lists/ | head -n 5
   ls -l --time-style=full-iso /var/lib/apt/periodic/update-success-stamp /var/cache/apt/pkgcache.bin 2>/dev/null
   ```
   Always report the last index refresh timestamp and note that counts reflect the local cache rather than live upstream state.
4. **Check `unattended-upgrades` & timers (read-only)**:
   ```bash
   systemctl is-enabled unattended-upgrades 2>/dev/null || true
   systemctl status unattended-upgrades apt-daily.timer apt-daily-upgrade.timer --no-pager -n 5 2>/dev/null || true
   tail -n 15 /var/log/unattended-upgrades/unattended-upgrades.log 2>/dev/null || true
   ```

## 2. Authorized Update Execution & Config Preservation

When the user explicitly requests an OS/package update (e.g., "アップデートしてください"), execute the full workflow after preflight checks pass:

1. **Verify privilege & refresh index**:
   ```bash
   sudo -n true && sudo apt-get update
   apt-get -s upgrade
   ```
   (If `apt-get -s upgrade` proposes unexpected removals or critical service restarts, pause and confirm; otherwise proceed. Take Section 3 SQLite backups first if DB-backed services will be restarted.)
2. **Run non-interactive, config-preserving upgrade**:
   - Never modify live databases or production state during maintenance.
   - Preserve existing local configuration files (e.g., reverse proxy, daemon, and systemd overrides):
   ```bash
   sudo DEBIAN_FRONTEND=noninteractive apt-get -y \
     -o Dpkg::Options::="--force-confdef" \
     -o Dpkg::Options::="--force-confold" upgrade
   ```
3. **Report results & reboot status**:
   Proceed to Section 4 verification (check `/var/run/reboot-required` without auto-rebooting, verify running services, and report upgraded/phased/held counts).

## 3. Fresh Consistent SQLite Backup & Rollback Plan

Before any risky service cutover or upgrade touching database-backed services:

1. **Use SQLite's online backup API** (never `cp` a live WAL-mode `.db` file
   without quiescing writers, as `-wal` changes can be missed):
   ```bash
   BACKUP_DIR="/var/backups/<service>/$(date +%Y%m%d-%H%M%S)"
   mkdir -p "$BACKUP_DIR"
   sqlite3 /path/to/live.db ".backup '$BACKUP_DIR/pre-cutover.db'"
   sqlite3 "$BACKUP_DIR/pre-cutover.db" "PRAGMA quick_check;"
   ```
2. **Prepare rollback before cutover**: Record the exact previous binary/config
   path and the verified `$BACKUP_DIR/pre-cutover.db` path so restoration is a
   single deterministic step if health checks fail.

## 4. Post-Maintenance & Reboot Verification

1. **Check reboot status without auto-rebooting**:
   ```bash
   ls -la /var/run/reboot-required /var/run/reboot-required.pkgs 2>/dev/null || echo "no reboot required"
   ```
   Defer host reboots to the coordinator/operator after active jobs drain.
2. **Verify services after maintenance or reboot**:
   - Confirm `systemctl status` / `systemctl --user status` for critical units.
   - Probe `/healthz` or `/readyz` endpoints and `docker ps` health states.

## 5. Unresolved Risks & Limitations

- `apt-get -s` simulates dependency resolution only; it cannot detect runtime
  ABI breakage in locally compiled binaries or custom container images.
- Unattended/concurrent OS maintenance jobs may hold `dpkg` locks; always wait
  or coordinate rather than forcing lock removal.
