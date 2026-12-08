# OWNER TASK: L-011 — Confirm VPS Still Running

**ID**: L-011
**Owner**: You (manual server action)
**Priority**: P0 — URGENT
**Status**: ⚠️ Pending
**Created**: December 7, 2026

---

## Context

The VPS hosting `vrenum.app` had a renewal date of approximately December 1, 2026. It has not been confirmed as still running since then. If the server is down, the production app is offline.

---

## Steps

1. **Check uptime monitor** — https://uptime.betterstack.com/team/t545038/monitors/4422808
   - If green: server is up, task done.
   - If red: proceed to step 2.

2. **SSH into server**
   ```bash
   ssh root@<vps-ip>
   ```
   Confirm Docker containers are running:
   ```bash
   docker ps
   ```

3. **If server is down — renew VPS**
   - Log into DigitalOcean (or your VPS provider)
   - Renew the droplet / add payment method
   - Restart if needed:
     ```bash
     docker compose up -d
     ```

4. **Confirm app is live**
   ```bash
   curl -f https://vrenum.app/health
   ```
   Expected: `{"status": "ok"}` or similar.

5. **Check pending deploy**
   - Last confirmed live commit: `e06e91ce`
   - Pending deploy: `d64707b7` (auto-fires on next CI pass to `main`)
   - If server is up but behind, push to `main` to trigger deploy.

---

## Done when

- BetterStack shows green
- `curl https://vrenum.app/health` returns 200
- `docker ps` shows all containers running
