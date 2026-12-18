# Contributing to Sakura AI

Start with a small reproducible case. Use invented IDs and messages. Redact credentials, private URLs, screenshots and database files. Read [SECURITY.md](SECURITY.md) for sensitive issues.

## Local checks

Use Python 3.11 or newer and a virtual environment.

```sh
python -m pip install -e . ruff
ruff check sakura tests
ruff format --check sakura tests
python -m unittest discover -s tests -v
python -m sakura --demo
```

Keep wire formats in the adapters. The core decides who can use the model and which notes it may receive. Add a regression test when changing pairing, identity boundaries or model payloads. Document new settings in both guides and leave paid optional features off by default.

## Optional manual smoke test

Use a private test room and a test account on each configured platform. A live chat consumes paid API usage. Do not include real messages, IDs or secrets in a test report.

1. Verify that an unlisted sender is ignored and an allowed sender receives help.
2. Send plain text in a group, then a prefixed message. Only the latter should get a reply.
3. Pair two accounts, verify a fictional note from the other DM, then unlink. Repeat after a restart.
4. With media enabled, send one small test image and request one short spoken reply. Verify the transcript and attachment on both platforms.
5. Remove test notes on both accounts. Report OS, Python and adapter versions and indicate which steps were simulated.

By contributing, you agree that your contributions are available under the MIT license.
