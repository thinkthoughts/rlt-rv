# RLT Studio (RLT-STUDIO-001, development)

A local-first research interface over the accepted RLT SDK 0.1.0.dev3. It runs on your machine, in your browser, with no
network, no account and no AI model. Every verdict comes from `rlt_sdk` and the pinned checkers behind it.

## Install

Studio is one more wheel in the environment that already holds the SDK. From a checkout, into a *separate* installation:

```sh
sh sdk/scripts/install.sh --prefix ~/rlt-studio-dev --bin-dir ~/rlt-studio-dev-bin
~/rlt-studio-dev/venv/bin/python -m pip install ./studio
```

It needs Linux, Python 3.10 or later, and nothing else: no third-party Python package and no JavaScript package.

## Start and stop

```sh
rlt-studio start              # prints the address to open; Ctrl-C stops
rlt-studio start --detach     # the same, in the background
rlt-studio url                # the address again, with this session's key
rlt-studio stop               # stops the server and whatever it is running
```

(`~/rlt-studio-dev/venv/bin/rlt-studio` with the installation above.) Data is kept in `~/.local/share/rlt-studio`, or where
`--root DIR` or `RLT_STUDIO_ROOT` says.

On a remote machine, keep it on loopback and use a tunnel:

```sh
ssh -N -L 8730:127.0.0.1:8730 USER@HOST       # on your own computer; then open the printed address there
```

## Optional Lean checkers

None is used because it happens to be on PATH. Register an executable for this root, then select it for each run:

```sh
rlt-studio backend register oxilean PATH/oxilean-verify
rlt-studio backend register nanoda PATH/rlt-oxi-nanoda-perdecl                     # the pinned upstream build
rlt-studio backend register nanoda-patched-candidate PATH/rlt-oxi-nanoda-perdecl   # a different checker, named as such
rlt-studio backend list
```

A build without a build record is listed as `UNESTABLISHED` and cannot be selected.

## A first study

1. **Workspaces**: register "Thirty as a product of primes", then acquire its example materials.
2. *Review what will run* shows the plan. Consent, and the pinned kernel runs seven obligations.
3. Reconcile, freeze (keep the manifest digest somewhere else), write the report, export the package.
4. *Inspect and replay*: inspect without running, give the digest you kept, and replay as reviewer with separate consent.
5. **Evidence** shows developer and reviewer records apart, and mathematical, computational and physical records apart.

## Tests

```sh
cd studio/tests
python -m unittest test_server test_workflows test_backends        # with the interpreter that has rlt-studio
sh browser-setup.sh DIR && . DIR/environment                       # a test browser, without root
RLT_STUDIO_PYTHON=.../venv/bin/python $RLT_STUDIO_TEST_PYTHON -m unittest test_browser
```

`RLT_STUDIO_TEST_OXILEAN`, `RLT_STUDIO_TEST_NANODA` and `RLT_STUDIO_TEST_NANODA_PATCHED` name builds for the tests that use
real checkers; without them those tests skip and say so. The acceptance procedure is `scripts/studio001-acceptance.sh`.

Scope, trust boundaries and the API: [docs/RLT-STUDIO-001.md](../docs/RLT-STUDIO-001.md).
