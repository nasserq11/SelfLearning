# Combined brief: Running 50-100 small cooperating services on one homelab VM: containers vs processes vs in-process actors (fact-check as of 2026-12-02)

## topic

Running 50-100 small cooperating services on one homelab VM: containers vs processes vs in-process actors (fact-check as of 2026-12-02)

## verdicts

### 1. 1. A slim Python asyncio service costs about 10 MB of private memory; about 18-25 MB with typical libraries (pydantic, numpy) and 40-70 MB with heavy ones (pand...

- **claim:** 1. A slim Python asyncio service costs about 10 MB of private memory; about 18-25 MB with typical libraries (pydantic, numpy) and 40-70 MB with heavy ones (pandas, onnxruntime); about 9 MB more is file-backed and shared between processes using the same files, including containers built from the same image layers.
- **verdict:** corrected

**corrected_claim:**

I re-measured this, outside Docker. An idle asyncio process has about 10 MB of anonymous (private) memory plus about 9-10 MB of file-backed memory, so 19-20 MB RSS. Typical libraries raise the private part to: about 12 MB with pydantic imported only; about 17 MB once a pydantic model is defined; about 16.5 MB with numpy; about 18-24 MB with both. The 40-70 MB for heavy libraries is RSS, not private memory. Importing onnxruntime costs about 24 MB private (48 MB RSS) and pandas about 43 MB private (68 MB RSS). Loading actual models adds much more. The file-backed part is not a fixed 9 MB: it grows to 16-26 MB with numpy, onnxruntime or pandas. It is shared only between processes that map the very same files. For containers that means the same image layer, such as a common base image that already contains the shared libraries. Identical content installed in separately built layers is not shared. nats-py 2.17.0 is a 97.8 kB pure-Python wheel with no required dependencies. The standard-library modules it imports add about 1.3 MB private on top of asyncio (measured). Its own code is an unmeasured estimate of 1-3 MB, so a slim NATS unit is roughly 12-14 MB private. All figures are idle; long-running services grow.


**evidence:**

Own re-measurement in this sandbox (x86-64, 4 vCPU, Linux 6.18.44; /proc/self/status and /proc/self/smaps_rollup; source_quality: own measurement, not under Docker, not on the target PC):
- CPython 3.12.3, no imports: 8.9 MB RSS / 3.0 MB anonymous.
- 3.12 plus asyncio with a loop run: 19.7 MB RSS / 10.1 anonymous / 9.6 file-backed; PSS 18.2 MB as a single process.
- 3.13.18 plus asyncio: 18.9 / 10.0 / 8.9.
- 3.13 plus asyncio plus `import pydantic` (2.13.5): 23.3 MB RSS / 12.1 anonymous. With one BaseModel defined and validated: 30.3 / 17.0. This matches the researcher's 29.6 / 17.0, so his figure includes building a model.
- Plus numpy 2.5.3: 32.6 / 16.5 (16.1 file-backed, 4 threads).
- Plus pydantic (import only) and numpy: 36.4 / 18.4.
- Plus pandas: 68.2 / 42.6 (25.6 file-backed).
- Plus onnxruntime 1.29.0 (import only): 47.9 / 24.0 (23.9 file-backed).
So the 'heavy' range is RSS; the private part is about 24-43 MB.

Docker overlayfs doc (primary): 'Multiple containers accessing the same file share a single page cache entry for that file.' Sharing is per file, which in practice means per layer. Docker 29 fresh installs default to the containerd image store, which uses the overlayfs snapshotter. The cited page describes the overlay2 driver, but the mechanism is the same overlayfs (inference).

PyPI JSON (primary): nats-py 2.17.0 was released 2026-11-17. The wheel is 97,786 bytes, and requires_dist lists only optional extras (aiohttp, fast-mail-parser, nkeys).

A static read of nats-py's source shows it imports only standard-library modules. Importing those on top of asyncio added 1.3 MB anonymous memory (measured). Importing nats itself was not possible: running code from the downloaded wheel was blocked by this session's permission policy.


**sources:**

- Own measurement in research sandbox (CPython 3.12.3 / 3.13.18, /proc/self/status, /proc/self/smaps_rollup)
- https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/storage/drivers/overlayfs-driver.md
- https://pypi.org/pypi/nats-py/json
- https://pypi.org/pypi/nats-py/2.17.0/json
- https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/release-notes/29.md


### 2. 2. Each container adds a containerd shim of about 11 MB RSS, so 100 one-unit containers need roughly 2.5-4 GB of RAM (more with heavy libraries). Packing the sa...

- **claim:** 2. Each container adds a containerd shim of about 11 MB RSS, so 100 one-unit containers need roughly 2.5-4 GB of RAM (more with heavy libraries). Packing the same 100 sub-units as tasks into about 20 region containers needs roughly 0.6-1 GB.
- **verdict:** corrected

**corrected_claim:**

One containerd-shim-runc-v2 process per Docker container is correct. The 11.02 MB figure, however, is summed RSS from a 2022-era benchmark (containerd 1.6.8, runc 1.1.4, a busybox container in a CRI pod). Much of it is the shim's shared program code; the current containerd v2.4.2 shim binary alone is 8.5 MB. The unique cost per container is therefore probably about 3-6 MB, an estimate: I found no containerd 2.x measurement. Totals for 100 one-unit containers depend mainly on what each unit imports:
- about 1.6-2.2 GB for slim asyncio + nats-py units;
- about 2.2-3 GB for units with pydantic models and/or numpy;
- over 4 GB only with heavier imports.
These are PSS-style estimates, not measured under Docker. Packing into about 20 region containers with the same libraries costs about 0.5-0.8 GB, plus about 10-40 kB per extra in-process sub-unit. The gap between the designs (about 1-2.5 GB) is affordable on the 64 GB target but significant on a small current PC. Heavy ML imports and model weights outweigh it either way.


**evidence:**

containerd/rust-extensions runc-shim README (primary): Go containerd-shim-runc-v2 measured 11.02 MB for one shim and 1106.52 MB for 100; the Rust shim measured 3.45 MB. Setup: 'busybox container inside a pod', containerd v1.6.8, runc v1.1.4, RSS summed from smaps. This is one dated benchmark.

The sandbox has containerd v2.4.2 (Go 1.27.4); its shim binary is 8,483,416 bytes. Program code is shared between shim processes, so each shim's unique cost is below its RSS. I could not measure it: starting dockerd or containers is outside this read-only task, and my web-search budget ran out before I could look for newer containerd 2.x measurements.

docker stats doc (primary): the CLI subtracts inactive_file from usage on cgroup v2.

Own re-measurement of in-process units: 1000 units, each with an asyncio.Queue and 2 tasks, cost 5.7 kB per unit (tracemalloc) and 9.5 kB per unit (anonymous RSS increase). This agrees with the researcher's 7.5 kB.

Derived arithmetic (estimates):
- Slim unit: 11.4 MB measured (asyncio plus nats-py's standard-library imports), plus 1-3 MB for nats-py's own code (estimate), plus 3-6 MB of shim, plus about 1 MB of kernel and daemon objects per container (network namespace, veth pair, cgroup, overlay mount; estimate). That is 16-22 MB per container, or 1.6-2.2 GB per 100.
- Typical unit (pydantic models plus numpy, about 18-24 MB private): 22-31 MB per container, or 2.2-3.1 GB per 100.
- Packed: 20 × (18-24 + 3-6 + about 1) MB ≈ 0.45-0.6 GB, plus 1-4 MB for 100 in-process units. Counted as RSS instead of PSS, about 0.6-1 GB.


**sources:**

- https://raw.githubusercontent.com/containerd/rust-extensions/main/crates/runc-shim/README.md
- https://raw.githubusercontent.com/docker/cli/master/docs/reference/commandline/container_stats.md
- Own measurement in research sandbox (containerd v2.4.2 shim binary size; asyncio task-unit marginal memory)


### 3. 3. Docker/Compose behaviours at this scale: restart policies react only to a container exiting, so an 'unhealthy' container keeps running; depends_on with servi...

- **claim:** 3. Docker/Compose behaviours at this scale: restart policies react only to a container exiting, so an 'unhealthy' container keeps running; depends_on with service_healthy only controls start-up order; Compose runs engine calls with no parallelism limit by default; the default json-file log driver never rotates logs.
- **verdict:** confirmed

**corrected_claim:**

Correct as stated. Current versions are Docker Engine 29.10.1 (2026-11-24) and Docker Compose v5.8.1 (2026-11-27): the Compose CLI moved from v2.x to v5.x, and the v2 line ended at v2.40.3 (2025-10-30). The 2.17, 2.20 and 2.20.2 labels in the claim are the versions in which those features first appeared.
- Restart policies act only when a container exits or the daemon restarts. An unhealthy container keeps running under plain Docker and Compose. Only Swarm mode shuts down and replaces unhealthy tasks.
- depends_on conditions affect start-up order only. 'restart: true' covers only restarts that Compose itself performs.
- `--parallel` defaults to -1 (unlimited); COMPOSE_PARALLEL_LIMIT overrides it.
- json-file is the default log driver and does not rotate. The local driver keeps at most 5 × 20 MB per container, with rotated files compressed, so 100 containers use at most about 10 GB of log content and less on disk.
- Caveat for lesions: unless-stopped keeps a manually stopped container down across daemon restarts, but the next `docker compose up` starts it again.


**evidence:**

moby daemon/health.go (master):
- Defaults: interval 30 s, timeout 30 s, start_period 0, start_interval 5 s, retries 3; the last 5 results are kept.
- After `retries` consecutive failures the code only calls h.SetStatus(Unhealthy) and LogContainerEvent('health_status: unhealthy'). There is no restart or kill.

moby's Swarm executor (daemon/cluster/executor/container/controller.go) does act: on ActionHealthStatusUnhealthy it calls r.Shutdown and returns ErrContainerUnhealthy, which fails the task.

Docker restart-policy page:
- The four policies are no, on-failure[:max-retries], always and unless-stopped, 'to control whether your containers start automatically when they exit, or when Docker restarts'.
- A policy takes effect only after the container has been up for at least 10 s.
- unless-stopped: '...isn't restarted even after Docker daemon restarts'.

Compose spec:
- depends_on conditions are service_started, service_healthy and service_completed_successfully.
- restart: true 'applies to an explicit restart controlled by a Compose operation, and excludes automated restart by the container runtime' (badge v2.17.0).
- required: false arrived in v2.20.0, start_interval in v2.20.2 and include in v2.20.0.
- deploy.resources limits cover cpus, memory and pids. init runs a PID-1 init that forwards signals and reaps processes.

docker/compose main branch: the flag is defined as `IntVar(&parallel, "parallel", -1, "Control max parallelism, -1 for unlimited")`. COMPOSE_PARALLEL_LIMIT applies when the flag is not set, and the backend's maxConcurrency also defaults to -1. go.mod names module github.com/docker/compose/v5; the Go module proxy lists v5.8.1 (2026-11-27) and v2.40.3 (2025-10-30).

Docker logging docs: json-file is the default, 'By default, no log-rotation is performed', and the local driver is recommended. The local driver 'preserves 100MB of log messages per container and uses automatic compression' (max-size 20m, max-file 5, compress true).

`docker compose up` reference: 'Builds, (re)creates, starts, and attaches to containers'.


**sources:**

- https://raw.githubusercontent.com/moby/moby/master/daemon/health.go
- https://raw.githubusercontent.com/moby/moby/master/daemon/cluster/executor/container/controller.go
- https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/containers/start-containers-automatically.md
- https://raw.githubusercontent.com/compose-spec/compose-spec/main/spec.md
- https://raw.githubusercontent.com/compose-spec/compose-spec/main/14-include.md
- https://raw.githubusercontent.com/compose-spec/compose-spec/main/deploy.md
- https://raw.githubusercontent.com/docker/compose/main/cmd/compose/compose.go
- https://raw.githubusercontent.com/docker/compose/main/pkg/compose/compose.go
- https://proxy.golang.org/github.com/docker/compose/v5/@latest
- https://proxy.golang.org/github.com/docker/compose/v2/@latest
- https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/logging/configure.md
- https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/logging/drivers/local.md
- https://raw.githubusercontent.com/docker/compose/main/docs/reference/compose_up.md
- https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/release-notes/29.md


### 4. 4. A single nats-server handles 100-200 client connections easily; the settings that matter are payload size, slow-consumer treatment and the client's reconnect...

- **claim:** 4. A single nats-server handles 100-200 client connections easily; the settings that matter are payload size, slow-consumer treatment and the client's reconnect defaults; /connz reports traffic per named connection.
- **verdict:** confirmed

**corrected_claim:**

Correct. Defaults verified: max_connections 64K, max_payload 1 MB (not recommended above 8 MB, maximum 64 MB), max_pending 64 MB, max_subscriptions 0 (unlimited), ping_interval 2m, ping_max 2, write_deadline 10s. Core NATS is at-most-once, and the server closes connections of slow consumers. nats-py subscriptions buffer 512Ki messages or 128 MiB and then drop with SlowConsumerError; reconnects default to 60 attempts 2 s apart.

Additions:
- nats-py's default retries also apply to the first connection. With the server down, `connect()` retries about 61 times, 2 s apart (calling error_cb each time), and then raises NoServersError.
- Once reconnect attempts run out, the client is closed for good.
- /connz (paged 1024 at a time, sortable by msgs_to and msgs_from) only exists if monitoring is enabled (http_port). It has no authentication.
- The latest stable nats-server is v2.15.3 (2026-11-11); v2.15.4 is at RC.2 and v2.13 was skipped.
- The NATS docs do say the server 'will try to use all host memory, not the resource limits set for the container, unless you specify GOMEMLIMIT'.


**evidence:**

NATS server configuration docs: the table rows give max_connections 64K; max_payload 1MB ('It is not recommended to use values over 8MB but max_payload can be set up to 64MB'); max_pending 64MB; max_subscriptions '0, unlimited'; ping_interval "2m"; ping_max 2; write_deadline "10s".

environment.md, verbatim: 'it will try to use all host memory, not the resource limits set for the container, unless you specify GOMEMLIMIT.'

Core NATS docs: 'best-effort, at-most-once message delivery'. slow.md: 'if a client is too slow the server will eventually cut them off by closing the connection.'

Monitoring README: /connz 'uses a paging mechanism which defaults to 1024 connections'. Sort options include msgs_to, msgs_from, pending and rtt. Each connection entry has name, in/out msgs and bytes, subscriptions, pending_bytes and rtt. Monitoring is enabled via http_port, the endpoint has no authentication, and the server keeps the last 10,000 closed connections.

nats-py 2.17.0 wheel and main branch:
- DEFAULT_RECONNECT_TIME_WAIT = 2 and DEFAULT_MAX_RECONNECT_ATTEMPTS = 60.
- DEFAULT_SUB_PENDING_MSGS_LIMIT = 512*1024 and DEFAULT_SUB_PENDING_BYTES_LIMIT = 128 MiB; overflow raises SlowConsumerError through the error callback.
- connect() loops through _select_next_server(), which retries a failed server until s.reconnects exceeds max_reconnect_attempts, sleeping reconnect_time_wait between attempts. With a negative value it keeps going ('Never stop reconnecting').

Go module proxy: nats-server v2.15.3 dated 2026-11-11T11:09Z. The version list includes v2.15.4-RC.2, v2.14.0 (2026-04-30) and v2.15.0 (2026-09-17), and has no v2.13.x.


**sources:**

- https://raw.githubusercontent.com/nats-io/nats.docs/master/running-a-nats-service/configuration/README.md
- https://raw.githubusercontent.com/nats-io/nats.docs/master/running-a-nats-service/environment.md
- https://raw.githubusercontent.com/nats-io/nats.docs/master/nats-concepts/core-nats/README.md
- https://raw.githubusercontent.com/nats-io/nats.docs/master/using-nats/developing-with-nats/events/slow.md
- https://raw.githubusercontent.com/nats-io/nats.docs/master/running-a-nats-service/nats_admin/monitoring/README.md
- https://raw.githubusercontent.com/nats-io/nats.py/main/nats/src/nats/aio/client.py
- https://raw.githubusercontent.com/nats-io/nats.py/main/nats/src/nats/aio/subscription.py
- https://pypi.org/pypi/nats-py/2.17.0/json
- https://proxy.golang.org/github.com/nats-io/nats-server/v2/@latest
- https://proxy.golang.org/github.com/nats-io/nats-server/v2/@v/list


### 5. 5. nats.micro in nats-py (present in 2.17.0) lets each sub-unit register as its own discoverable service answering PING, INFO and STATS, even when many units sh...

- **claim:** 5. nats.micro in nats-py (present in 2.17.0) lets each sub-unit register as its own discoverable service answering PING, INFO and STATS, even when many units share one process or connection; it only measures request/reply endpoints, not publish/subscribe traffic.
- **verdict:** confirmed

**corrected_claim:**

Correct for nats-py 2.17.0, with three additions.
- ADR-32 revision 5 (2024-08-08) made queue groups optional, but nats-py 2.17.0 cannot turn them off: it uses `config.queue_group or "q"`, so even an empty string becomes 'q'.
- Each add_service() creates 9 control subscriptions (PING, INFO and STATS, each on the all-services, by-name and by-name-plus-id subjects) plus one per endpoint. Each has its own long-running asyncio task.
- An endpoint handles its requests one at a time per service instance, because nats-py runs a subscription's callbacks sequentially.
Stats are num_requests, num_errors, last_error, processing_time and average_processing_time, in nanoseconds (perf_counter_ns). The service id is a fresh NUID for each service object. Plain subscriptions are not counted.


**evidence:**

nats-py 2.17.0 wheel, inspected in memory without importing it:
- nats/micro/ ships __init__.py, request.py and service.py; add_service(nc, config=None, **kwargs) starts the service.
- DEFAULT_QUEUE_GROUP = "q"; the endpoint constructor does `self._queue_group = config.queue_group or DEFAULT_QUEUE_GROUP` and subscribes with queue=self._queue_group.
- NAME_REGEX = ^[A-Za-z0-9\-_]+$, and the version is checked against SEMVER_REGEX.
- `self._id = client._nuid.next()`.
- start() subscribes each of PING, INFO and STATS to control_subject(verb, None, None), (verb, name, None) and (verb, name, id).
- _handle_request counts num_requests, records num_errors and last_error on exceptions, and times with perf_counter_ns.

ADR-32: status Implemented. Release history includes rev 5 '2024-08-08 Optional queue groups, immutable metadata'. Text: 'All service request handlers operate under the default queue group q... Unless the option to create a normal subscription without a queue group is activated.'

NATS services docs: the protocol 'doesn't require any special functionality from the NATS server or JetStream.'

natscli service_command.go: app.Command("service"...).Alias("micro") with list, info, stats, ping, request and serve.


**sources:**

- https://pypi.org/pypi/nats-py/2.17.0/json
- https://raw.githubusercontent.com/nats-io/nats.py/main/nats/src/nats/micro/service.py
- https://raw.githubusercontent.com/nats-io/nats-architecture-and-design/main/adr/ADR-32.md
- https://raw.githubusercontent.com/nats-io/nats.docs/master/using-nats/developing-with-nats/services/README.md
- https://raw.githubusercontent.com/nats-io/natscli/main/cli/service_command.go


### 6. 6. Running sub-units as asyncio tasks in one process is two to three orders of magnitude cheaper than one interpreter each, but isolates nothing: a CPU-bound or...

- **claim:** 6. Running sub-units as asyncio tasks in one process is two to three orders of magnitude cheaper than one interpreter each, but isolates nothing: a CPU-bound or blocking sub-unit stalls all others, a crash or OOM kill takes them all down, and asyncio.TaskGroup is the wrong supervisor because it cancels every sibling at the first failure.
- **verdict:** confirmed

**corrected_claim:**

Correct. Each in-process unit costs about 6-10 kB, against about 10-25 MB for its own interpreter, roughly 1,000-4,000 times less. If every unit also has its own NATS connection, the gap is still 250 times or more.

One clarification about nats-py: there is not a task per message. Each subscription has one long-lived task (_wait_for_msgs) that runs that subscription's callbacks one after another. Handler exceptions go to error_cb and the loop continues, but a slow callback delays everything queued behind it on that subscription.


**evidence:**

Own re-measurement: 1000 units, each with a Queue and 2 tasks, cost 5.7 kB per unit (tracemalloc) and 9.5 kB per unit (anonymous RSS increase).

CPython 3.12 asyncio-dev.rst: 'if a function performs a CPU-intensive calculation for 1 second, all concurrent asyncio Tasks and IO operations would be delayed by 1 second'. In debug mode, 'Callbacks taking longer than 100 milliseconds are logged' (loop.slow_callback_duration).

asyncio-task.rst: 'The first time any of the tasks belonging to the group fails with an exception other than asyncio.CancelledError, the remaining tasks in the group are cancelled.'

nats-py subscription.py: _start() creates one _wait_for_msgs task per subscription. That task awaits self._cb(msg) for each queued message in turn, catches Exception and passes it to error_cb.


**sources:**

- https://raw.githubusercontent.com/python/cpython/3.12/Doc/library/asyncio-dev.rst
- https://raw.githubusercontent.com/python/cpython/3.12/Doc/library/asyncio-task.rst
- https://raw.githubusercontent.com/nats-io/nats.py/main/nats/src/nats/aio/subscription.py
- Own measurement in research sandbox (marginal memory of asyncio task units)


### 7. 7. Running sub-units as separate processes inside one region container (s6-overlay, supervisord or a small custom supervisor) contains crashes and allows per-un...

- **claim:** 7. Running sub-units as separate processes inside one region container (s6-overlay, supervisord or a small custom supervisor) contains crashes and allows per-unit restarts; forking from a parent that already imported the shared libraries, with gc.freeze, cuts memory sharply; but all processes share the container's limits, and on OOM the kernel may kill a different process than the culprit.
- **verdict:** corrected

**corrected_claim:**

Mostly correct, with four corrections.
(a) The memory saving from fork plus gc.freeze is real; I reproduced it. It only applies when a Python parent forks the workers itself: a custom supervisor, a gunicorn-style preload, or multiprocessing fork or forkserver with preload. s6-overlay and supervisord fork and then exec a fresh program, so their children get only file-backed sharing and still cost about 10-24 MB private each.
(b) Preloading numpy starts OpenBLAS threads, so the parent forks while multithreaded. POSIX calls this unsafe, and Python 3.12 emits a DeprecationWarning. Set OPENBLAS_NUM_THREADS=1 (and OMP_NUM_THREADS=1) before preloading. Open NATS connections and event loops only after the fork.
(c) Docker leaves memory.oom.group at 0. The kernel's OOM killer picks the process with the highest badness (roughly RSS plus swap), so the largest process dies, not necessarily the one that is leaking.
(d) Per-process caps are only partly unavailable. Nested cgroups are out, because Docker mounts /sys/fs/cgroup read-only in normal containers and has no flag for memory.oom.group or memory.high (Podman has --cgroup-conf). But inside the container you can still use setrlimit(RLIMIT_DATA), which counts mmap since Linux 4.7 and acts as a crude per-process cap. You can also raise workers' oom_score_adj, which needs no privilege, so the supervisor is killed last.


**evidence:**

Own reproduction (CPython 3.13.18, asyncio + numpy + a pydantic model): the parent called gc.disable() and gc.freeze() and forked 8 children. Idle children averaged RSS 29.3 / PSS 4.9 / Private_Dirty 1.9 MB. After light work (2000 validations, numpy calls, gc.collect) they averaged PSS 5.5 / Private_Dirty 2.3 MB.

numpy import starts 4 threads on 4 vCPUs, and 1 thread with OPENBLAS_NUM_THREADS=1 (measured).

CPython 3.12 docs:
- gc.rst gives the gc.disable(), gc.freeze() before fork, gc.enable() in the child pattern.
- os.rst: 'Changed in version 3.12: If Python is able to detect that your process has multiple threads, os.fork() now raises a DeprecationWarning'.
- multiprocessing.rst: fork is 'Currently the default on POSIX except macOS'; set_forkserver_preload exists.
- 3.14 whatsnew: forkserver is the default on Unix other than macOS.

Supervisor:
- supervisor/process.py _spawn_as_child forks and then calls options.execve(filename, argv, env).
- supervisor 4.3.0 was released 2025-08-23 (PyPI).
- docs/introduction.rst describes 'process groups'.

s6-overlay README: 'one *thing* per container ... This may involve multiple processes'; services restart by default, and a finish script plus /run/s6/basedir/bin/halt stops the container.

Docker multi-service doc: one service per container is best practice, 'It's ok to have multiple processes', and it recommends --init.

Kernel cgroup-v2.rst: memory.oom.group 'The default value is "0"'. proc.rst: badness is a proportion of allowed memory based on current memory and swap use, and oom_score_adj 'may be reduced no lower than the last value set by a CAP_SYS_RESOURCE process'.

Docker and runc:
- moby daemon/oci_linux.go and daemon/daemon_unix.go contain no memory.oom.group handling.
- opencontainers/cgroups systemd/v2.go sets OOMPolicy or memory.oom.group only when the spec's Unified map contains it.
- moby daemon/pkg/oci/defaults.go mounts /sys/fs/cgroup with options ro, nosuid, noexec, nodev.
- The Podman docs document --cgroup-conf=KEY=VALUE.

getrlimit(2) source: RLIMIT_DATA 'affects calls to brk(2), sbrk(2), and (since Linux 4.7) mmap(2)'.


**sources:**

- Own measurement in research sandbox (forked-after-preload children; numpy thread count)
- https://raw.githubusercontent.com/python/cpython/3.12/Doc/library/gc.rst
- https://raw.githubusercontent.com/python/cpython/3.12/Doc/library/os.rst
- https://raw.githubusercontent.com/python/cpython/3.12/Doc/library/multiprocessing.rst
- https://raw.githubusercontent.com/python/cpython/3.14/Doc/whatsnew/3.14.rst
- https://raw.githubusercontent.com/Supervisor/supervisor/main/supervisor/process.py
- https://raw.githubusercontent.com/Supervisor/supervisor/main/docs/introduction.rst
- https://pypi.org/pypi/supervisor/json
- https://raw.githubusercontent.com/just-containers/s6-overlay/master/README.md
- https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/containers/multi-service_container.md
- https://raw.githubusercontent.com/torvalds/linux/master/Documentation/admin-guide/cgroup-v2.rst
- https://raw.githubusercontent.com/torvalds/linux/master/Documentation/filesystems/proc.rst
- https://raw.githubusercontent.com/moby/moby/master/daemon/oci_linux.go
- https://raw.githubusercontent.com/moby/moby/master/daemon/pkg/oci/defaults.go
- https://raw.githubusercontent.com/opencontainers/cgroups/main/systemd/v2.go
- https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/cgroup-conf.md
- https://raw.githubusercontent.com/mkerrisk/man-pages/master/man2/getrlimit.2



## missed_points

- [load_bearing=true; source_quality=primary] Tool versions have moved on.
  - Docker Engine is 29.x (29.10.1, 2026-11-24). Since 29.0 the containerd image store is the default on fresh installs, and cgroup v1 is deprecated, so plan for cgroup v2 semantics.
  - The Compose CLI is v5 (module github.com/docker/compose/v5, v5.8.1, 2026-11-27); the v2 line ended at v2.40.3 (2025-10-30).
  - containerd 2.x (v2.4.2 in this sandbox) runs the shims.
  Sources: https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/release-notes/29.md ; https://proxy.golang.org/github.com/docker/compose/v5/@latest
- [load_bearing=true; source_quality=primary] Swarm mode is the exception for unhealthy containers. moby's Swarm executor shuts down a container whose health status becomes unhealthy and fails the task, so the orchestrator replaces it; plain Docker and Compose never do this. Options for 'restart on unhealthy':
  - give each unit an internal watchdog that exits non-zero, so the restart policy fires;
  - run a small watcher on health_status events;
  - run single-node Swarm.
  Source: https://raw.githubusercontent.com/moby/moby/master/daemon/cluster/executor/container/controller.go
- [load_bearing=true; source_quality=primary] A plain `docker stop` is not a lasting lesion. `docker compose up` '(re)creates, starts' services, so a container stopped by hand comes back on the next up. Durable lesions belong in configuration (profiles, scale/replicas 0) or in a lesion flag that the unit itself honours.
  Source: https://raw.githubusercontent.com/docker/compose/main/docs/reference/compose_up.md
- [load_bearing=false; source_quality=primary + inference] Healthchecks are exec probes: each one starts a new process inside the container. Defaults are interval 30 s, timeout 30 s, retries 3, start_interval 5 s, and the last 5 results are kept. With about 100 containers, a `python -c` probe means roughly 3 interpreter launches per second (about 20 MB and tens of ms of CPU each; this cost is my inference). Prefer a cheap probe, such as `test` on a heartbeat file's age, or rely on the in-process watchdog.
  Sources: https://raw.githubusercontent.com/moby/moby/master/daemon/health.go ; https://raw.githubusercontent.com/moby/buildkit/master/frontend/dockerfile/docs/reference.md
- [load_bearing=true; source_quality=own measurement + primary] numpy's OpenBLAS starts about one thread per CPU in every process at import: 4 threads on 4 vCPUs, and 1 with OPENBLAS_NUM_THREADS=1 (measured). With many unit processes on a 16-32-thread host this:
  - produces thousands of threads and CPU oversubscription;
  - uses up pids limits, which count threads (docker stats PIDS column, pids_limit, deploy.resources.limits.pids);
  - turns fork-after-preload into an unsafe fork of a multithreaded process.
  Set OPENBLAS_NUM_THREADS=1, OMP_NUM_THREADS=1 and onnxruntime's intra/inter-op thread counts per unit.
  Sources: https://raw.githubusercontent.com/docker/cli/master/docs/reference/commandline/container_stats.md ; https://raw.githubusercontent.com/python/cpython/3.12/Doc/library/os.rst
- [load_bearing=true; source_quality=primary] nats-py handles each subscription's messages one after another, and every micro endpoint is a subscription. One slow handler, for example one waiting seconds for an LLM answer from the brainstem, therefore holds up all later requests to that endpoint instance, and the backlog can end in SlowConsumerError. Long work must be spawned as tasks behind a semaphore, or the unit needs several service instances.
  Sources: https://raw.githubusercontent.com/nats-io/nats.py/main/nats/src/nats/aio/subscription.py ; https://raw.githubusercontent.com/nats-io/nats.py/main/nats/src/nats/micro/service.py
- [load_bearing=true; source_quality=primary] nats-py connection lifecycle in 2.17.0:
  - The first connect retries by default: about 61 attempts, 2 s apart, calling error_cb each time, then NoServersError. Units therefore tolerate NATS starting a little later, but crash after about 2 minutes.
  - Once reconnect attempts are exhausted the client is closed for good and never recovers. Use max_reconnect_attempts=-1, or exit the process from closed_cb so Docker restarts it.
  - While disconnected, publishes are buffered up to pending_size (2 MB), after which OutboundBufferLimitError is raised. Core NATS messages sent during an outage are otherwise lost.
  - Quirk: in nats-py's server selection, 0 does NOT mean 'no retries'. A server is only discarded when the limit is greater than 0.
  Source: https://raw.githubusercontent.com/nats-io/nats.py/main/nats/src/nats/aio/client.py
- [load_bearing=false; source_quality=primary] NATS operations:
  - The monitoring endpoints (/connz, /varz, /subsz) are off unless http_port is set, have no authentication, and bind to 0.0.0.0 by default. Bind them to localhost.
  - By default the server briefly stalls a fast publisher (2-5 ms per message, at most 10 ms per read loop) once a subscriber's outbound buffer passes 75% of max_pending; the no_fast_producer_stall option turns this off. A single stuck region could add small delays to the thalamus broadcast.
  Sources: https://raw.githubusercontent.com/nats-io/nats.docs/master/running-a-nats-service/nats_admin/monitoring/README.md ; https://raw.githubusercontent.com/nats-io/nats-server/main/server/client.go ; https://raw.githubusercontent.com/nats-io/nats.docs/master/running-a-nats-service/configuration/README.md
- [load_bearing=true; source_quality=primary + own measurement] Choosing s6-overlay or supervisord gives up the memory saving. Both fork and then exec a fresh interpreter, so each sub-unit process still costs about 10-24 MB private. Only a Python parent that preloads and then forks gets PSS of about 5 MB per child (reproduced). That parent must be single-threaded when it forks, and children must create their event loop and NATS connection after the fork. Python 3.14+ changes the multiprocessing default to forkserver, so set the start method explicitly.
  Sources: https://raw.githubusercontent.com/Supervisor/supervisor/main/supervisor/process.py ; https://raw.githubusercontent.com/python/cpython/3.14/Doc/whatsnew/3.14.rst
- [load_bearing=false; source_quality=primary] Memory isolation inside one Docker container:
  - /sys/fs/cgroup is mounted read-only, so you cannot create nested per-process cgroups.
  - Docker has no knob for memory.high (throttle instead of OOM) or memory.oom.group; Podman does, via --cgroup-conf (Podman v6.2.1 / v5.8.11, 2026-11-24).
  - In-container tools that do work: setrlimit(RLIMIT_DATA), and raising workers' oom_score_adj so the supervisor survives.
  Sources: https://raw.githubusercontent.com/moby/moby/master/daemon/pkg/oci/defaults.go ; https://raw.githubusercontent.com/containers/podman/main/docs/source/markdown/options/cgroup-conf.md ; https://raw.githubusercontent.com/torvalds/linux/master/Documentation/admin-guide/cgroup-v2.rst
- [load_bearing=false; source_quality=primary + inference] Page-cache sharing works per file and layer. Build every region image FROM one base image that already contains Python and the shared libraries (numpy, pydantic, nats-py). Per-image `pip install` layers do not share pages. cgroup v2 also charges a shared page to whichever cgroup touched it first, so per-container memory figures from docker stats are skewed, and file-backed pages are not split between containers.
  Sources: https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/storage/drivers/overlayfs-driver.md ; https://raw.githubusercontent.com/torvalds/linux/master/Documentation/admin-guide/cgroup-v2.rst (Memory Ownership)
- [load_bearing=false; source_quality=primary] 'By default, when the Docker daemon terminates, it shuts down running containers.' Every Docker upgrade or daemon crash therefore stops the whole brain unless `live-restore` is enabled in daemon.json.
  Source: https://raw.githubusercontent.com/docker/docs/main/content/manuals/engine/daemon/live-restore.md
- [load_bearing=false; source_quality=primary] Python versions.
  - 3.12 has been security-only (source releases only) since its final bugfix release, 3.12.10, on 2025-04-08. 3.15.0 final was scheduled for 2026-10-09.
  - 3.14 adds concurrent.interpreters (subinterpreters: process-like isolation inside one process), a possible middle option between tasks and processes. Its docs warn that each interpreter 'uses more memory than necessary' and that 'many third-party extension modules on PyPI are not yet compatible'. It is not a near-term option for units that need numpy, pydantic-core or onnxruntime.
  Sources: https://raw.githubusercontent.com/python/peps/main/peps/pep-0693.rst ; https://raw.githubusercontent.com/python/peps/main/peps/pep-0790.rst ; https://raw.githubusercontent.com/python/cpython/3.14/Doc/whatsnew/3.14.rst
- [load_bearing=false; source_quality=primary code, behaviour UNVERIFIED with Docker] containerd's runc shim puts containers that carry the same OCI annotation `io.containerd.runc.v2.group` into one shared shim process. Docker passes `--annotation` and Compose `annotations` (Compose v2.18+) into the OCI spec, so grouping might remove most of the per-container shim cost. This is not tested end to end, and it would make a single shim a shared point of failure.
  Sources: https://raw.githubusercontent.com/containerd/containerd/main/cmd/containerd-shim-runc-v2/manager/manager_linux.go ; https://raw.githubusercontent.com/moby/moby/master/daemon/oci_linux.go ; https://raw.githubusercontent.com/docker/cli/master/docs/reference/commandline/container_run.md
- [load_bearing=true; source_quality=memory, UNVERIFIED because the web-search budget ran out] Every process that initializes CUDA gets its own CUDA context, which takes hundreds of MB of VRAM depending on CUDA version and lazy loading. Splitting regions into many processes is only safe for the 16-24 GB GPU budget if sub-unit processes never touch CUDA and all GPU work goes through the brainstem gateway. Check this against NVIDIA's documentation before relying on it.
- [load_bearing=false; source_quality=primary] The Compose spec now defines a top-level `jobs` element with schedule triggers, which could later host the nightly sleep and retraining runs. It is marked 'Compose NEXT', meaning no released Compose supports it yet, so do not design around it.
  Source: https://raw.githubusercontent.com/compose-spec/compose-spec/main/spec.md
- [process note] Two checks could not be completed:
  - My web-search budget ran out partway through. I could not look for a containerd 2.x shim memory measurement or verify CUDA context sizes. Everything else was checked against primary sources fetched by URL.
  - The session's permission policy blocked importing the nats-py wheel to measure its memory, so its own code cost is an estimate.

