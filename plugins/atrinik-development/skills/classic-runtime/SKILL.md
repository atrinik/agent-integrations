---
name: classic-runtime
description: Run and verify a local Classic Atrinik server and client with classic/tools/dev/run-local, including prerequisites, behavioral proof, logs, and cleanup. Use for Classic gameplay, rendering, persistence, or connection checks that need a running system.
---

# Classic runtime verification

Choose a concrete observation before starting: for example, the player enters
the expected map, a second connection receives the changed packet correctly, or
a saved value survives a controlled restart. Name the action and expected result
so process health cannot be mistaken for feature proof.

## Resolve prerequisites and ownership

Read the Classic root `README.md` (Building, and Running a local server and
client) and the affected component guides. Run everything from one owned
`classic` worktree. `tools/dev/run-local` owns the local lifecycle: it builds
the chosen preset in the pinned `classic-build` image, starts the server in that
image on a free UDP port on 127.0.0.1 with its own state directory, starts the
client in the `linux-build` runtime image with your desktop session and GPU, and
writes logs under the build directory. Do not launch bare server or client
processes, reuse another task's state directory, or stop a container you did not
start. The plugin does not authorize starting services or altering resources.

When an `atrinik` MCP connection is available, use it for guidance and
navigation with an explicit Classic profile and component. Compare its source
commit with the local checkout; local files win for uncommitted changes. MCP
availability grants no runtime authority.

Confirm prerequisites appropriate to the requested proof:

- Docker and Python 3 on a Linux host; the build and server need only the
  public `classic-build` image.
- For a client: the private `linux-build` image (`docker login ghcr.io` with a
  token that can read atrinik packages, done by the host owner, never by
  printing a token), a desktop session, and a GPU: `--gpu nvidia` with the
  NVIDIA Container Toolkit, or `--gpu mesa --render-device /dev/dri/renderD128`.
  On X11, set `XAUTHORITY` if the session leaves it unset.
- Audio output for audible checks (`--no-audio` otherwise).

Do not infer those capabilities from a successful configure or a server log.
State a real missing prerequisite and continue unaffected checks; never present
an unobserved behavior as passing.

Give each task its own state directory, distinct from concurrent work, and pass
it with `--state`. run-local locks the state directory for the whole run,
across presets, before it builds, so a second run on the same state fails at
once with status 2. A build also syncs dependencies and prepares shaders in
inputs every preset of the worktree shares, so build in one run at a time: a
second concurrent run in the same worktree must use `--no-build` on an
already-built preset, started after the first run reports its server. Replace `STATE` in the examples with that directory, for
example `build/run-local-states/my-task`; never point it at the checkout or your
home directory.

## Start, observe, and stop

There is no account or scenario provisioning: create the account and character
in the client. Start a server and client together, or only a server when you
connect another client yourself:

```sh
tools/dev/run-local --state STATE --gpu mesa --render-device /dev/dri/renderD128
tools/dev/run-local --state STATE --server-only
```

run-local prints the server address and certificate fingerprint, the state
directory, and the log directory (`build/integrated-<preset>/run-local/<state
label>/logs`, with `server.log` and `client.log`). When the client exits, the
server stops too. Exit status 0 is a clean stop; 1 names the containers that
failed (read their logs); 2 prints `run-local: <reason>` for a failed build,
missing build, lock conflict, or server that never became ready; an interrupt exits with 128
plus the signal number (130 for Ctrl-C, 143 for SIGTERM). Do
not claim a failed start succeeded or proceed past a failed prerequisite.

Without a terminal you cannot close the client window or press Ctrl-C. Prefer
`--exit-after` for bounded checks. Otherwise start run-local in the background,
note its process ID, and stop it with SIGTERM to that PID: run-local then
stops every container it started (SIGINT and SIGHUP do the same). Never stop it
with SIGKILL or `docker stop`, which leave or kill containers outside its
cleanup.

For a bounded smoke run against an existing build, reuse it and stop after a
fixed time:

```sh
tools/dev/run-local --state STATE --no-build --exit-after 60 --gpu mesa --render-device /dev/dri/renderD128
```

For the server's offline modes, which open no listener, pass server arguments
after `--`; it runs once in the foreground, starts no client, prints the
server output to its own stdout instead of `server.log`, and exits with the
server's status:

```sh
tools/dev/run-local --state STATE --offline -- --content_benchmark=/maps/a
```

Confirm the expected services are up, then perform the planned feature action.
Observe the result through the actual client/server path. Capture only the
minimal nonsecret evidence needed to distinguish the expected behavior from the
prior failure. For connection changes include reconnect; for persistence
changes include the save, stop, start, and load cycle on your own state
directory. Live rendering or sound claims need appropriate visual or audible
evidence.

Asset verification follows the actual transport: the server stages immutable
asset bytes and size/digest metadata temporarily, independent of transport.
Authenticated QUIC delivers game data and client map/resource assets. An optional
`http_url` refers to an externally operated origin. Do not add a bundled HTTP
server or treat temporary asset staging as permanent player/runtime storage.

State persists between runs. Delete a state directory only when it is this
task's own and a fresh fixture is needed; shared or uncertain ownership is a
reason to leave it intact and report it. End every run even after a failed
feature check, and confirm no container you started is still running. Container
names end in run-local's process ID, so filter on your own (replace `PID`):

```sh
docker ps --filter 'name=atrinik-run-local-.*-PID$'
```

## Deliver reproducible evidence

Include the worktree and revision, preset, state directory, prerequisites,
expected behavior, and actual result. Give the exact run-local command used so
another authorized operator can reproduce the run, and quote only bounded,
sanitized log excerpts. Say whether the run stopped cleanly and whether state
was retained. Omit credentials, tokens, and private local metadata. Separate
test success, process health, and observed feature results.
