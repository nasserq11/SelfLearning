# Researcher report: Running 50-100 small cooperating services on one homelab VM: containers vs processes vs in-process actors (Gestalt sub-units)

## topic

Running 50-100 small cooperating services on one homelab VM: containers vs processes vs in-process actors (Gestalt sub-units)

## summary

Running 50-100 single-sub-unit Python containers on one VM works, but it costs real memory. In my measurements, Python 3.12 with asyncio needs about 10 MB of private memory per interpreter, and 18-25 MB once pydantic or numpy are imported. Each container also adds a containerd shim (about 11 MB RSS in a containerd benchmark). So 100 one-unit containers need roughly 2.5-4 GB of RAM, against about 0.6-1 GB when the same sub-units run as asyncio tasks inside about 20 region containers. Idle CPU is close to zero and NATS message handling is cheap. The scale-related costs are Docker healthchecks (each check starts a new process inside the container, and a Python check costs 12-74 ms of CPU), logs (the default json-file driver never rotates), and the fact that Docker never restarts a container just because it is unhealthy. NATS is not a constraint: the default limit is 64K connections, /connz reports traffic per named connection, and nats.micro in nats-py 2.17 lets every sub-unit register as its own discoverable service (PING/INFO/STATS) even when several share a process. JetStream is not needed for messaging, since core NATS's at-most-once delivery fits the global-workspace broadcast. Its KV store is still the natural place to keep lesion and config state so it survives restarts. The real trade-off between deployment styles is isolation. Containers give per-unit resource limits, crash containment and clean stop-based lesions. Processes inside a region container contain crashes but share one memory limit. Asyncio tasks are two to three orders of magnitude cheaper but share one event loop, so one bad sub-unit can stall or kill the others. Ray actors are just processes plus a heavy runtime with its own messaging layer, so they add nothing here, and subinterpreters need Python 3.14 or later. Recommendation: make the sub-unit, not the container, the first-class unit on the bus (its own NATS connection, micro service, control and heartbeat subjects, and a lesion gate in a shared runtime). A per-stage deployment file then places units in task, process or container mode and generates the Compose file: pack by region on the CPU-only infant PC, and on the 24 GB server move experimental, heavy or fragile units into their own containers. Caveat: the web-search budget ran out early and several doc sites were unreachable. The evidence therefore comes from the same docs as hosted on GitHub, project source code, PyPI metadata and my own sandbox measurements. Docker start-up time and shim overhead on the user's real host still need measuring.

## findings

### 1. A slim Python asyncio service costs about 10 MB of private (unshared) memory for the interpreter plus asyncio. That rises to about 18-25 MB with typical librari...

- **claim:** A slim Python asyncio service costs about 10 MB of private (unshared) memory for the interpreter plus asyncio. That rises to about 18-25 MB with typical libraries (pydantic, numpy) and 40-70 MB with heavy ones (pandas, onnxruntime). About 9 MB more is file-backed and shared between processes that use the same files, including containers built from the same image layers.

**evidence:**

My measurements in this research sandbox (x86-64 Xeon, Linux 6.18, CPython 3.12.3 and 3.13.18; read from /proc/self/status and /proc/<pid>/smaps_rollup). Python 3.12 with no imports: 8.9 MB RSS (3.0 MB anonymous). Python 3.12 plus asyncio: 19.2 MB RSS (10.0 MB anonymous, 9.2 MB file-backed). Ten concurrent idle 3.12 asyncio processes: RSS 19.5 MB, PSS 10.9 MB, Private_Dirty 10.0 MB and Shared_Clean 9.4 MB each. Python 3.13 with asyncio plus pydantic: 29.6 MB RSS (17.0 anonymous); plus numpy: 32.5 MB (16.4 anonymous); plus both: 42.8 MB RSS, and PSS 20.1 MB / Private_Dirty 18.1 MB across 8 processes; plus pandas: 68 MB RSS; plus onnxruntime (import only): 48 MB RSS. nats-py is a 98 kB pure-Python wheel with no dependencies (PyPI), so it should add only a few MB; I could not measure it because it is not installed here. Docker's overlay2 docs say that multiple containers reading the same file share one page-cache entry. Caveat: I measured outside Docker, in a sandbox, not on the target PC.


**sources:**

- Own measurement in the research sandbox via /proc/<pid>/smaps_rollup (CPython 3.12.3 / 3.13.18)
- https://github.com/docker/docs/blob/main/content/manuals/engine/storage/drivers/overlayfs-driver.md
- https://pypi.org/project/nats-py/

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 2. Each container also adds a containerd shim process of about 11 MB RSS. So 100 one-unit containers need roughly 2.5-4 GB of RAM, more if units import heavy libra...

- **claim:** Each container also adds a containerd shim process of about 11 MB RSS. So 100 one-unit containers need roughly 2.5-4 GB of RAM, more if units import heavy libraries. Packing the same 100 sub-units as tasks into about 20 region containers needs roughly 0.6-1 GB.

**evidence:**

The containerd rust-extensions README benchmark (containerd v1.6.8, runc v1.1.4, busybox container, RSS summed from smaps) measured the Go containerd-shim-runc-v2 at 11.02 MB per container and 1106.52 MB for 100, against 3.45 MB for the Rust shim. RSS double-counts the shim's shared binary pages, so the unique cost per container is probably lower. This is a single benchmark from the 2022 era and may be out of date for containerd 2.x. Totals, combining this with the previous finding: 18-25 MB private per typical unit plus 5-11 MB of shim gives about 25-35 MB per container, so about 2.5-3.5 GB for 100. Packed: 20 interpreters at 25-40 MB, plus 20 shims, plus the cost per extra sub-unit. I measured that cost at about 7.5 kB for a task-based unit with a queue and two tasks, and about 40 kB for a stream connection with 3 tasks and a 32 kB buffer, as a stand-in for one NATS connection per unit. Note that docker stats on cgroup v2 subtracts inactive_file from usage, so compare PSS or anonymous memory, not raw RSS. These totals are derived estimates, not measured under Docker.


**sources:**

- https://github.com/containerd/rust-extensions/blob/main/crates/runc-shim/README.md
- https://github.com/docker/cli/blob/master/docs/reference/commandline/container_stats.md
- Own measurement in the research sandbox (asyncio task units and socketpair stream connections)

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 3. Idle asyncio units use almost no CPU, and handling messages is cheap. At 100 containers the main idle CPU cost is Docker healthchecks, because each check starts...

- **claim:** Idle asyncio units use almost no CPU, and handling messages is cheap. At 100 containers the main idle CPU cost is Docker healthchecks, because each check starts a new process inside the container. A shell test costs about 1 ms of CPU; a check that starts Python costs 12-74 ms.

**evidence:**

In moby's daemon/health.go, each health probe runs as an exec in the container (NewExecConfig, registerExecCommand), with defaults of 30 s interval, 30 s timeout and 5 s start interval. The Dockerfile reference gives a default of 3 retries and says --start-interval needs Engine 25.0 or later. My sandbox measurements: `sh -c 'test -f'` costs 1.0 ms of CPU per run, `python3.12 -c pass` 11.6 ms, and python3.12 importing asyncio, socket and json 72.9 ms. This excludes the cost of the exec path itself (dockerd, containerd, runc), which I could not measure. With 100 containers at the default 30 s interval that is 3.3 checks per second, so Python-based checks would use about 4-25% of one core, and six times that at a 5 s interval. The nats-py client pings the server every 120 s by default. My in-process floor for message handling was 3.0 µs of CPU per message (decoding a ~300-byte JSON payload, an asyncio queue and a trivial handler, CPython 3.12). Real NATS hops add socket and pure-Python protocol work, which I did not measure; my estimate is tens of µs. Even so, 1,000 deliveries per second (for example a 10 Hz broadcast to 100 units) should stay at a few percent of one core.


**sources:**

- https://github.com/moby/moby/blob/master/daemon/health.go
- https://github.com/moby/buildkit/blob/master/frontend/dockerfile/docs/reference.md
- https://github.com/nats-io/nats.py/blob/main/nats/src/nats/aio/client.py
- Own measurement in the research sandbox (process start-up CPU and asyncio message loop)

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** medium

### 4. Docker and Compose behaviours that matter at this scale: restart policies react only to a container exiting, so an 'unhealthy' container keeps running. depends_...

- **claim:** Docker and Compose behaviours that matter at this scale: restart policies react only to a container exiting, so an 'unhealthy' container keeps running. depends_on with service_healthy only controls start-up order. Compose runs Docker engine calls with no parallelism limit by default. The default json-file log driver never rotates logs.

**evidence:**

moby's health.go marks the container Unhealthy and emits a health_status event, with no restart action in that path. Docker's restart-policy docs list no, on-failure[:max-retries], always and unless-stopped, all triggered by the container exiting. unless-stopped keeps a manually stopped container stopped even after the daemon restarts, which suits lesioned containers. Compose spec on depends_on: the conditions are service_started, service_healthy and service_completed_successfully. 'restart: true' applies only to restarts Compose itself performs, not runtime restarts. 'required: false' exists from Compose 2.20, and healthcheck start_interval from Compose 2.20.2. Compose source: the --parallel flag defaults to -1 ('unlimited') and can be overridden with COMPOSE_PARALLEL_LIMIT. Compose also offers include (2.20+), profiles, YAML fragments and x- extension fields for keeping 100 services manageable; deploy.resources.limits for cpus, memory and pids; and init: true for a PID-1 process that reaps child processes. Docker's logging docs: json-file is the default and performs no rotation. They recommend the local driver instead, which by default keeps 5 compressed files of 20 MB each, i.e. 100 MB per container and up to 10 GB for 100 containers.


**sources:**

- https://github.com/moby/moby/blob/master/daemon/health.go
- https://github.com/docker/docs/blob/main/content/manuals/engine/containers/start-containers-automatically.md
- https://github.com/compose-spec/compose-spec/blob/main/spec.md
- https://github.com/compose-spec/compose-spec/blob/main/14-include.md
- https://github.com/compose-spec/compose-spec/blob/main/deploy.md
- https://github.com/docker/compose/blob/main/cmd/compose/compose.go
- https://github.com/docker/docs/blob/main/content/manuals/engine/logging/configure.md
- https://github.com/docker/docs/blob/main/content/manuals/engine/logging/drivers/local.md

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 5. A single nats-server handles 100-200 client connections easily. The settings that matter are payload size, how slow consumers are treated, and the client's reco...

- **claim:** A single nats-server handles 100-200 client connections easily. The settings that matter are payload size, how slow consumers are treated, and the client's reconnect defaults. /connz reports traffic per named connection, which means per unit if every unit connects separately.

**evidence:**

NATS configuration docs: max_connections defaults to 64K. max_payload defaults to 1 MB, is not recommended above 8 MB, and can be set to at most 64 MB. max_pending is 64 MB per connection, ping_interval 2m, ping_max 2, write_deadline 10s, and max_subscriptions is unlimited. Core NATS is best-effort, at-most-once delivery, and the server closes connections whose clients cannot keep up ('slow consumers'). In nats-py, each subscription buffers up to 512Ki messages or 128 MiB by default and drops anything beyond that with SlowConsumerError. nats-py gives up reconnecting after 60 attempts 2 s apart (DEFAULT_MAX_RECONNECT_ATTEMPTS, DEFAULT_RECONNECT_TIME_WAIT). A negative value means it never stops, and this also applies to the first connection attempt. /connz lists, per connection, its name, messages and bytes in and out, subscriptions, pending_bytes and rtt. Results can be sorted by msgs_to or msgs_from and are paged 1024 at a time. The NATS docs also warn that nats-server will try to use all host memory, ignoring container limits, unless GOMEMLIMIT is set. The latest nats-server release is v2.15.3 (Nov 2026).


**sources:**

- https://github.com/nats-io/nats.docs/blob/master/running-a-nats-service/configuration/README.md
- https://github.com/nats-io/nats.docs/blob/master/nats-concepts/core-nats/README.md
- https://github.com/nats-io/nats.docs/blob/master/using-nats/developing-with-nats/events/slow.md
- https://github.com/nats-io/nats.py/blob/main/nats/src/nats/aio/subscription.py
- https://github.com/nats-io/nats.py/blob/main/nats/src/nats/aio/client.py
- https://github.com/nats-io/nats.docs/blob/master/running-a-nats-service/nats_admin/monitoring/README.md
- https://github.com/nats-io/nats.docs/blob/master/running-a-nats-service/environment.md
- https://github.com/nats-io/nats-server/releases

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 6. The nats.micro module in nats-py (present in 2.17.0) lets each sub-unit register as its own discoverable service answering PING, INFO and STATS, even when many ...

- **claim:** The nats.micro module in nats-py (present in 2.17.0) lets each sub-unit register as its own discoverable service answering PING, INFO and STATS, even when many units share one process or connection. It only measures request/reply endpoints, not publish/subscribe traffic.

**evidence:**

`nats.micro.add_service(nc, name=..., version=..., description=..., metadata=..., queue_group=..., stats_handler=...)` starts a service that subscribes to $SRV.PING, $SRV.INFO and $SRV.STATS at three levels: all services, by name, and by name plus id. The name may contain only letters, digits, dash and underscore (no dots), and the version must be semver. Services can have groups and endpoints. nats-py always subscribes endpoints with a queue group, default 'q', so requests are load-balanced across instances of the same service. Stats per endpoint are num_requests, num_errors, last_error, processing_time and average_processing_time (in ns), plus custom data from stats_handler. The service id is a new random NUID every time the service starts. The NATS CLI has `nats service` (alias `micro`) with list, info, stats, ping and request. The NATS docs say this services protocol needs no special server features (ADR-32, status Implemented). Plain subscriptions, such as listening to the global-workspace broadcast, are not counted in micro stats.


**sources:**

- https://github.com/nats-io/nats.py/blob/main/nats/src/nats/micro/service.py
- https://github.com/nats-io/nats.py/blob/main/nats/src/nats/micro/__init__.py
- https://github.com/nats-io/nats.py/releases
- https://github.com/nats-io/nats-architecture-and-design/blob/main/adr/ADR-32.md
- https://github.com/nats-io/nats.docs/blob/master/using-nats/developing-with-nats/services/README.md
- https://github.com/nats-io/natscli/blob/main/cli/service_command.go

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 7. Gestalt's real-time messaging does not need JetStream. JetStream is still the cheapest way to persist control state (lesion flags, settings, developmental stage...

- **claim:** Gestalt's real-time messaging does not need JetStream. JetStream is still the cheapest way to persist control state (lesion flags, settings, developmental stage) and to keep a replayable event log, but its default storage limits must be capped.

**evidence:**

Core NATS delivers at most once; JetStream adds storage and replay with at-least-once and exactly-once delivery. The JetStream KV store offers put, get, delete, purge, keys, compare-and-set create/update, TTLs and bucket limits, and is built on streams named KV_*. nats-py 2.x includes KV with watch support (its v2.7.0 release notes mention kv.watch). JetStream defaults are max_memory_store = 75% of available memory and max_file_store = 1 TB; the docs' example config uses 1 GB of memory and 10 GB of file storage. The newer standalone package nats-key-value requires Python 3.13 or later, so a Python 3.12 build would use nats-py's built-in KV.


**sources:**

- https://github.com/nats-io/nats.docs/blob/master/nats-concepts/jetstream/README.md
- https://github.com/nats-io/nats.docs/blob/master/nats-concepts/jetstream/key-value-store/README.md
- https://github.com/nats-io/nats.docs/blob/master/running-a-nats-service/configuration/README.md
- https://github.com/nats-io/nats.py/releases/tag/v2.7.0
- https://pypi.org/project/nats-key-value/

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** high

### 8. The Python NATS packages and Python itself are changing (check again if this is read much later). nats-py 2.17.0 is the stable asyncio client for Python 3.12. T...

- **claim:** The Python NATS packages and Python itself are changing (check again if this is read much later). nats-py 2.17.0 is the stable asyncio client for Python 3.12. The new nats-core and nats-key-value packages need Python 3.13 or later. Python 3.12 has received only security fixes since April 2025, and Python 3.15 is already released.

**evidence:**

From PyPI: nats-py 2.17.0, uploaded 2026-11-17, requires Python >=3.7, no dependencies, 98 kB wheel. nats-core 0.3.0, 2026-11-17, requires >=3.13. nats-jetstream 0.3.0, 2026-05-10, requires >=3.11. nats-key-value 0.1.0, 2026-05-05, requires >=3.13. The nats.py GitHub releases page shows a nats-core/v0.3.0 release that documents migrating from nats.aio. PEP 693: 3.12.10 (2025-04-08) was the last regular bugfix release, and security fixes continue until October 2028. The CPython 3.15 branch is at 3.15.2 (final).


**sources:**

- https://pypi.org/project/nats-py/
- https://pypi.org/project/nats-core/
- https://pypi.org/project/nats-jetstream/
- https://github.com/nats-io/nats.py/releases
- https://github.com/python/peps/blob/main/peps/pep-0693.rst
- https://github.com/python/cpython/blob/3.15/Doc/whatsnew/3.15.rst

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** high

### 9. Running sub-units as asyncio tasks in one process is two to three orders of magnitude cheaper than giving each its own interpreter, but it isolates nothing. A C...

- **claim:** Running sub-units as asyncio tasks in one process is two to three orders of magnitude cheaper than giving each its own interpreter, but it isolates nothing. A CPU-bound or blocking sub-unit stalls all the others, a crash or out-of-memory kill takes them all down, and asyncio.TaskGroup is the wrong supervisor because it cancels every sibling at the first failure.

**evidence:**

Measured: 100 in-process sub-units, each with a queue and two tasks, added 0.73 MB in total (about 7.5 kB per unit). A stream connection with 3 tasks and a 32 kB buffer added about 40 kB, compared with 10-18 MB for an extra interpreter. Python's asyncio development guide: a function that computes for 1 s delays all other tasks and I/O by 1 s, and debug mode logs callbacks longer than 100 ms (loop.slow_callback_duration). Python 3.12 asyncio docs: the first time a TaskGroup task fails with anything other than CancelledError, the remaining tasks are cancelled. On the plus side, nats-py runs each subscription callback in its own task (_wait_for_msgs) and passes handler exceptions to error_cb, so an exception in one handler does not crash the event loop, and micro endpoints record errors in num_errors and last_error.


**sources:**

- https://github.com/python/cpython/blob/3.12/Doc/library/asyncio-dev.rst
- https://github.com/python/cpython/blob/3.12/Doc/library/asyncio-task.rst
- https://github.com/nats-io/nats.py/blob/main/nats/src/nats/aio/subscription.py
- Own measurement in the research sandbox (marginal memory of asyncio task units)

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** high

### 10. Running sub-units as separate processes inside one region container (under s6-overlay, supervisord or a small custom supervisor) contains crashes and allows per...

- **claim:** Running sub-units as separate processes inside one region container (under s6-overlay, supervisord or a small custom supervisor) contains crashes and allows per-unit restarts. Forking the processes from a parent that has already imported the shared libraries, with gc.freeze, cuts their memory sharply. The catch is that all processes share the container's resource limits, and when memory runs out the kernel may kill a different process than the one causing the problem.

**evidence:**

The s6-overlay README argues for 'one *thing* per container': multiple processes are fine, any number of long-running services can be supervised, and the container should stop when 'the thing' stops. Docker's docs call one service per container best practice but say multiple processes are fine, and recommend --init (Compose init: true) to reap child processes. supervisord 4.3.0 (Aug 2025) supports process groups and start/stop control. My measurement (CPython 3.13, asyncio+numpy+pydantic, 8 idle processes): separately started interpreters used PSS 20.1 MB / Private_Dirty 18.1 MB each. Children forked after the parent preloaded the same modules, with gc.disable() and gc.freeze(), used PSS 4.3 MB / Private_Dirty 1.8 MB each. This was measured idle; running children will gradually copy more of the shared pages. Python's gc docs recommend exactly this disable/freeze/enable pattern for forking. multiprocessing.set_forkserver_preload exists, and Python 3.14 made forkserver the default start method on Linux. Linux cgroup v2: memory.oom.group defaults to 0, so on an out-of-memory event the kernel kills individual processes inside the group rather than the whole group. I could not verify whether Docker changes that setting; I believe it does not. In any case, per-process memory caps inside one container are not readily available.


**sources:**

- https://github.com/just-containers/s6-overlay/blob/master/README.md
- https://github.com/docker/docs/blob/main/content/manuals/engine/containers/multi-service_container.md
- https://github.com/Supervisor/supervisor/blob/main/docs/introduction.rst
- https://github.com/python/cpython/blob/3.12/Doc/library/gc.rst
- https://github.com/python/cpython/blob/3.12/Doc/library/multiprocessing.rst
- https://github.com/python/cpython/blob/3.14/Doc/whatsnew/3.14.rst
- https://github.com/torvalds/linux/blob/master/Documentation/admin-guide/cgroup-v2.rst
- Own measurement in the research sandbox (spawned vs forked-after-preload processes)

- **source_quality:** primary
- **load_bearing:** True
- **confidence:** medium

### 11. Ray actors would give named, killable, restartable units. But each actor is its own worker process, so it saves no memory compared with process mode, and Ray ad...

- **claim:** Ray actors would give named, killable, restartable units. But each actor is its own worker process, so it saves no memory compared with process mode, and Ray adds its own runtime, its own messaging layer and a large default object store. That makes it a poor fit for a single VM where NATS is the bus.

**evidence:**

The Ray README describes actors as 'stateful worker processes created in the cluster'. Ray's source sets the object store to 30% of available memory by default, capped at 200 GB (DEFAULT_OBJECT_STORE_MEMORY_PROPORTION = 0.3), and actors take max_restarts and lifetime='detached' options. The ray 2.60.1 wheel for Python 3.12 on Linux is 79.3 MB, against 98 kB for nats-py. Calls between Ray actors bypass NATS, so NATS discovery, permissions, /connz statistics and bus-level lesions would not cover them. I could not verify how much memory Ray's own background services (GCS, raylet, dashboard) use, because docs.ray.io was unreachable.


**sources:**

- https://github.com/ray-project/ray/blob/master/README.md
- https://github.com/ray-project/ray/blob/master/python/ray/_private/ray_constants.py
- https://github.com/ray-project/ray/blob/master/python/ray/actor.py
- https://pypi.org/project/ray/

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** medium

### 12. Subinterpreters (several isolated Python interpreters inside one process) could one day sit between task mode and process mode, but they cannot be used from Pyt...

- **claim:** Subinterpreters (several isolated Python interpreters inside one process) could one day sit between task mode and process mode, but they cannot be used from Python code on 3.12, and on 3.14 they still have significant limitations.

**evidence:**

Python 3.12 'What's New' (PEP 684): a separate GIL per interpreter is 'currently only available through the C-API'. Python 3.14 'What's New' (PEP 734): the new concurrent.interpreters module offers 'the isolation of processes with the efficiency of threads'. Its listed current limitations are that starting an interpreter is not yet optimised, each interpreter uses more memory than necessary, there are few ways to share objects, and many third-party extension modules on PyPI are not yet compatible (all standard-library modules are). 3.14 also adds InterpreterPoolExecutor.


**sources:**

- https://github.com/python/cpython/blob/3.12/Doc/whatsnew/3.12.rst
- https://github.com/python/cpython/blob/3.14/Doc/whatsnew/3.14.rst

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** high

### 13. Without Docker, systemd template units on the VM give per-unit resource limits and a watchdog that restarts hung services, which Docker lacks. For Docker itself...

- **claim:** Without Docker, systemd template units on the VM give per-unit resource limits and a watchdog that restarts hung services, which Docker lacks. For Docker itself, Proxmox still recommends running application containers inside a QEMU VM when you want maximum isolation; Proxmox's own OCI application containers are a technology preview.

**evidence:**

systemd.service WatchdogSec=: the service must regularly send WATCHDOG=1 via sd_notify. If it misses the deadline it is marked failed and killed with SIGABRT, and with Restart=on-failure, on-watchdog, on-abnormal or always it is restarted automatically. systemd.resource-control MemoryMax= sets an absolute memory limit for one unit. Proxmox's pct documentation: creating application containers from OCI images is a technology preview, and 'nesting containers inside a Proxmox QEMU VM remains a recommended practice' when you need maximum isolation and live migration.


**sources:**

- https://github.com/systemd/systemd/blob/main/man/systemd.service.xml
- https://github.com/systemd/systemd/blob/main/man/systemd.resource-control.xml
- https://github.com/proxmox/pve-docs/blob/master/pct.adoc

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** medium

### 14. NATS offers lesion-experiment tools that work regardless of where a unit runs. 'No responders' makes a request to a missing unit fail at once instead of timing ...

- **claim:** NATS offers lesion-experiment tools that work regardless of where a unit runs. 'No responders' makes a request to a missing unit fail at once instead of timing out. If each unit connects with its own credentials, per-user subject permissions plus a live config reload can cut one specific connection pathway (a 'tract') between units.

**evidence:**

NATS request-reply docs: when a client opts in (headers are needed), a request sent to a subject with no subscribers immediately gets an empty reply with status 503; nats-py raises NoRespondersError. Authorization docs: each user can have publish and subscribe allow/deny lists with wildcards, and deny wins where they overlap. Request-reply then needs _INBOX.> or allow_responses. The configuration docs say most config changes can be reloaded by signalling the server, without restarting it or disconnecting clients.


**sources:**

- https://github.com/nats-io/nats.docs/blob/master/nats-concepts/core-nats/request-reply/reqreply.md
- https://github.com/nats-io/nats.py/blob/main/nats/src/nats/errors.py
- https://github.com/nats-io/nats.docs/blob/master/running-a-nats-service/configuration/securing_nats/authorization.md
- https://github.com/nats-io/nats.docs/blob/master/running-a-nats-service/configuration/README.md

- **source_quality:** primary
- **load_bearing:** False
- **confidence:** high


## design_implications

- Treat the sub-unit, not the container, as the unit of identity. Each sub-unit gets: a subject prefix <region>.<sub> (for example hippocampus.ca3); a nats.micro service named <region>-<sub> (micro names cannot contain dots); its own NATS connection named like gestalt:<region>.<sub>@<host>; a heartbeat subject hb.<region>.<sub>; and control subjects ctl.<region>.<sub>.*, handled by the shared runtime rather than by unit code. A sub-unit is then addressable, discoverable and switch-offable the same way whether it is packed with its region or runs alone.
- Ship one image (gestalt-unit) containing a generic 'unit host' runtime with three placement modes. Task mode (the default): sub-units run as supervised asyncio tasks. Process mode: one child process per unit, forked after preloading shared imports and calling gc.freeze, or run under s6-overlay or supervisord. Container mode: a host that runs exactly one unit. Co-located units never call each other directly; everything goes over NATS (tens of µs per hop), so lesions, permissions and statistics behave the same in every mode.
- Keep placement in a versioned deployment file per stage and hardware (for example deploy/infant-cpu.yaml and deploy/server-24g.yaml), mapping hosts to units, modes and resource limits. A small generator turns it into compose.yaml: one service per host, YAML anchors and x- fields to avoid repetition, profiles for experiment sets, and include for per-region files. Moving a unit between packed and standalone is then a one-line edit plus `docker compose up -d`. The host should refuse to start a unit that already answers $SRV.PING.<name>, so a unit cannot accidentally run in two places.
- Infant CPU-only PC: about one container per region (15-20) plus infrastructure (NATS, Postgres, the LLM server, brainstem). Run sub-units as tasks, and use process mode only for CPU-heavy or crash-prone units. Budget about 0.6-1 GB for the whole Python layer, instead of about 2.5-4 GB for 100 single-unit containers. Set cpus limits so CPU LLM inference cannot starve the regions, and set COMPOSE_PARALLEL_LIMIT to about 4-8 so 20+ Python hosts do not all start importing at once.
- 24 GB GPU server (64 GB RAM): same unit code and the same default packing. Only the brainstem and model-server containers get GPU device reservations. Give these units their own containers, with memory, cpus and pids limits: experimental units, units changed by nightly training, CPU-heavy units, units with unusual dependencies, and targets of lesion studies that need hard isolation. Running every sub-unit in its own container (about 3-4 GB RAM for 100) is affordable here if wanted.
- Supervision: in task mode, give each unit its own supervisor coroutine that restarts only that unit, with exponential backoff and a cap on restart frequency that eventually makes the whole host exit. Never put all units under one asyncio.TaskGroup. Add a watchdog thread that calls os._exit() if the event loop stalls for more than N seconds, because Docker will not restart a container that is merely 'unhealthy'. Use restart: unless-stopped so a lesioned (manually stopped) container stays down across reboots.
- Health checking: use NATS heartbeats and micro PING as the real liveness signal. A 'roll call' service can compare the deployment file against $SRV.PING replies. Keep Docker healthchecks for infrastructure, or at most a shell test of a heartbeat file's age; never start Python inside a healthcheck at 100 containers. Units do not need depends_on on NATS: connect with max_reconnect_attempts=-1 and they wait and reconnect forever.
- NATS client settings per unit: set name; set max_reconnect_attempts=-1; lower the per-subscription buffers to about 1-10k messages (pending_msgs_limit) and 8-32 MB (pending_bytes_limit), down from the 512Ki-message / 128 MiB defaults; and add an error_cb that counts slow-consumer drops into the unit's stats. Keep payloads to a few KB; store large data in Postgres or an object store and send a reference.
- Subject naming that works with wildcards: gw.broadcast (the thalamic winner, core NATS, newest message wins); gw.bid.<region>.<sub>; sig.<region>.<sub>.<signal>; rpc.<region>.<sub>.<op> for micro request/reply endpoints; ctl.<region>.<sub>.<verb> plus ctl.<region>.> and ctl.all.>; hb.<region>.<sub>. Wildcards let you address or lesion a whole region or a single nucleus with one subject.
- Lesions at three levels. Soft: the runtime's per-unit bus gate drops, weakens or adds noise to a unit's inputs or outputs; this is reversible and is stored in a JetStream KV bucket so a restarted unit comes back still lesioned. Tract: per-unit NATS users with publish and subscribe allow-lists generated from the connectome; denying one subject and reloading the config cuts one pathway. Hard: stop the task, process or container. Turn on no-responders so callers of a lesioned unit fail immediately, and log every lesion change to a stream as the experiment record.
- Enable JetStream only with explicit limits (for example max_memory_store 256 MB, and max_file_store sized to the disk). Use it for the control-state KV bucket and, optionally, an experience log for replay; keep all real-time traffic on core NATS. If the NATS container has a memory limit, set GOMEMLIMIT too.
- Logging: in daemon.json, set log-driver to local with max-size 5-10m and max-file 3 (worst case about 1.5-3 GB for 100 containers). Log JSON lines that include the unit name, so logs from packed hosts can still be filtered per unit.
- Build an 'anatomy scan' dashboard listing every sub-unit with its placement and health, from three sources: `nats service ls` and `nats service stats` (requests, errors and latency per unit); NATS /connz sorted by msgs_to and msgs_from (publish/subscribe traffic per unit, thanks to one connection per unit); and heartbeats carrying lesion state and event-loop lag.
- Granularity rule: make nuclei, subfields and layers first-class bus units (tens up to about 100). Represent cortical columns and other repeated micro-circuits (hundreds or more) as vector arrays inside one unit with an index, not as separate micro services or containers.
- Keep torch and CUDA out of the unit image. Every extra interpreter that imports heavy libraries costs 30-70+ MB of RAM, and every process that initialises CUDA holds its own context in GPU memory (typically hundreds of MB; not verified here). Units call the brainstem for all model inference.
- Hide the NATS client behind a thin internal Bus interface, so nats-py 2.x can later be swapped for nats-core once Gestalt moves to Python 3.13+ (3.12 is security-fix-only). Revisit subinterpreter-based packing (concurrent.interpreters, Python 3.14+) later as a middle ground between task mode and process mode.
- A micro service's id is a new random value every time it starts. For stable identity, use service metadata (unit, instance index, placement, stage), not the id.

## open_questions

- What are the infant PC's actual RAM, core count and operating system? On Windows or macOS, Docker Desktop runs everything inside its own VM with its own memory cap. This decides whether 100 single-unit containers are tolerable there or whether packing is mandatory.
- On the real Docker host, measure `docker compose up -d` wall time and steady-state memory (PSS plus shim) for 20 versus 100 minimal nats-py containers. I could not run containers here, and the shim figure comes from a containerd 1.6.8-era benchmark.
- What thalamic cycle rate, per-unit message rates, payload sizes and per-cycle latency budget are intended? These are needed to confirm that Python NATS hops are negligible; I estimated tens of µs per hop but did not measure nats-py.
- Which flows must never be lost (for example episodic encoding into the hippocampus)? Those need acknowledged request/reply or JetStream at-least-once delivery; everything else can stay at-most-once.
- Will nightly training or 'growing bigger' generate or modify sub-unit code? If so, should those units always run in their own containers with resource caps, a read-only filesystem and no network access beyond NATS?
- Do lesion studies need per-unit resource isolation and crash containment (container mode), or is functional silencing (a soft lesion through the bus gate) enough for most experiments?
- Should per-unit NATS credentials ('connectome as permissions') be introduced from day one or later? They add config generation and reloads, but they enable tract lesions and prevent accidental cross-talk between units.
- Staying on Python 3.12 rules out nats-core (needs 3.13+) and standard-library subinterpreters (3.14+). Is moving the infant build to 3.13 or 3.14 acceptable?
- Not verified in this pass: memory of Ray's background services, nats-py's own memory per connection, and the exec overhead of Docker healthchecks. The web-search budget ran out after two searches, and docs.docker.com, docs.nats.io, docs.ray.io and docs.python.org were unreachable from this session, so I used the same docs as hosted on GitHub, project source code, PyPI metadata and sandbox measurements. A follow-up pass with search would help.

