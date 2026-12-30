# RLT-PRUFOLD-001B — B02 attempt 001

2026-12-30. Operator-supplied tmux transcript from Dan Hawkley. Candidate 38ee3fae65dfddb5ecf60cd14818a6bebdd7ccd2. Workspace /home/dan/rlt-prufold-sp1-b02.WVZCx1. No independently authenticated remote collection.

Compiler checksum OK; guest 1.100.1-dev with unknown compiler commit/date, LLVM 23.1.5, requested target present. Host rustc 1.100.0 full commit 0ef1bc386059596dada8fb65b50425aab2ea637a, cargo 1.100.0 (3acc79c0c 2026-11-05). The runner reached its user systemd scope test and refused because DBUS_SESSION_BUS_ADDRESS and XDG_RUNTIME_DIR were not defined / bus connection failed. The sealed runner tests scope before SP1 clone/build. No SP1 compilation or proof started. B02 BLOCKED due to resource-isolation preflight. B03/B04/B05 NOT_RUN.

Recovery: inspect whether an existing user systemd manager/socket is running; if available explicitly supply its legitimate runtime directory and bus address and retry exact candidate only after identical scope-limit test succeeds. Do not bypass resource guard. If no user bus exists or cgroup controller limits are unavailable, register a different enforceable resource runner before build; do not start privileged compilation or modify system service persistence without approval. Retain attempt 001 workspace.
