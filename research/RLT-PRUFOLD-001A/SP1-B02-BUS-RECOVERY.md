# RLT-PRUFOLD-001B — B02 resource-isolation recovery

2026-12-30. Dan Hawkley supplied terminal output following blocked attempt 001 (32056b4548386c57c36c210a9b08cfe3c0a6d16a).

Reported existing user manager State=lingering, Linger=yes, RuntimePath=/run/user/1001 with bus socket present. With XDG_RUNTIME_DIR=/run/user/1001 and DBUS_SESSION_BUS_ADDRESS=unix:path=/run/user/1001/bus, user ran systemd-run --user --scope -p MemoryMax=20G -p MemorySwapMax=0 -p CPUQuota=200% true. Output: Running scope as unit run-r9c014d517cec4f7f875d3b9c0291c25a.scope. No new service persistence requested or changed. This is operator-reported scope test success, not an independent measurement of enforcement.

Retry exact sealed B02 candidate 38ee3fae65dfddb5ecf60cd14818a6bebdd7ccd2 with the existing runtime/bus environment set in the invoking shell (including inside tmux), not a new code candidate. Original resource controls, identity checks, and fail-closed behavior remain unchanged. B02 build outcome pending, proof stages NOT_RUN. Preserve attempt 001 workspace.
