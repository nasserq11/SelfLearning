# Kill switch

How to stop SelfLearning at once, what each way does, and how to come back.
The brain never holds Proxmox credentials, so nothing it does can block these.

## The three ways, from quickest to most complete

| Way | Where | What happens |
|---|---|---|
| **Proxmox web UI** | `https://<host>:8006` → VM `brain` (101) → **Stop** | The brain VM is switched off at once (like pulling its plug). Autostart stays on, so it comes back after a host reboot. |
| **`qm stop 101`** | SSH or console on the host | Same as the web UI. |
| **`sl-kill`** | SSH or console on the host | The full kill switch below. Use this one unless you are in a hurry. |

## `sl-kill`

```bash
sl-kill "why I pulled the switch"     # stop now
sl-kill --graceful "reason"           # try a clean 60 s shutdown first
sl-kill --status                      # what is running, what is locked
sl-kill --undo                        # make it startable again (starts nothing)
```

What `sl-kill` does, in this order:

1. **Stops the brain VM (101) and the sandbox VM (103) immediately** with `qm stop --skiplock`
   (it works even while a backup or snapshot holds a lock). A hard stop is safe for the data:
   Postgres writes ahead and ZFS is copy-on-write, so the next start replays the log.
   `--graceful` asks for a clean shutdown first and stops hard after 60 s.
2. **Disables their autostart** (`onboot 0`), so a host reboot or a power cut does not bring them back.
3. **Disables the governor's Proxmox user** (`slgovernor@pve`). Its API token may normally start the
   brain VM (for example after a GPU fault); with the user disabled the token is refused.
4. **Keeps the governor VM (102) running.** It holds the audit trail (AUDIT mirror), the signing key,
   the alarms and ntfy. It will notice the brain is gone and raise an alarm; that is expected.
5. Writes `/etc/selflearning/killed` (time and reason) and logs every step to `/var/log/sl-kill.log`.

`sl-kill` needs nothing but `qm` and `pveum` on the host. It reads the VM ids from
`/etc/selflearning/proxmox.env` (`SL_BRAIN_VMID`, `SL_SANDBOX_VMID`, `SL_GOVERNOR_VMID`) and falls back
to 101, 103 and 102. `setup-host.sh --apply` installs it as `/usr/local/sbin/sl-kill`.

## Coming back

```bash
sl-kill --undo "checked the logs, all fine"
qm start 103          # sandbox
qm start 101          # brain
```

`--undo` turns autostart and the governor's user back on but **starts nothing**. You start the VMs
yourself, when you are ready. When the brain starts, gpu-steward (from M4b) comes up in DAY mode with
the last signed champion and never resumes a training run on its own.

Before starting it again you may want to look at: `/var/log/sl-kill.log`, the governor's AUDIT mirror
and alarms, the brain's last digest, and the Proxmox task log (Datacenter → Tasks). To go back to an
earlier state, restore the brain from Proxmox Backup Server (README, step 13) or roll back one of the
nightly snapshots (`qm listsnapshot 101`, `qm rollback 101 <name>`) before starting it.

## If the host itself is unreachable

- **Console:** a keyboard and screen on the box (or IPMI if you have it): log in as root and run `sl-kill`.
- **Power button:** one short press makes the host shut down cleanly. Proxmox stops the VMs in reverse
  start order (brain first, governor last). Autostart is still on, so they come back with the host:
  run `sl-kill` as soon as you can log in, before they start again (the brain waits for the governor).
- **Pulling the power** is the last resort. ZFS and Postgres survive it; the UPS will ride through
  unless you also switch it off.

## Softer stops (later milestones)

Not every problem needs the kill switch:

- In **face**: *Stop for today*, *vacation*, *pause learning* (M5).
- **SAFE mode** (M4): llm-main serves the base model with every adapter at 0, memory is read-only,
  skills, actions and initiative are off, and the governor raises an alarm.
- **Firewall only:** `sl-fw window close all` closes every update window; `pvesh set
  /cluster/firewall/options --enable 0` is *not* a stop (it opens the network) and is only for
  recovering from a firewall mistake.

## Drill

Do it once when the three VMs are first running (M0), and again after M4 and at birth:

1. `sl-kill "drill"` → brain and sandbox stop, `sl-kill --status` shows autostart off and the governor
   user disabled, the governor stays up.
2. Reboot the host → only the governor starts.
3. `sl-kill --undo "drill done"`, start sandbox and brain, check `nvidia-smi` in the brain.
