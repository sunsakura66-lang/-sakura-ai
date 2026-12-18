# Security and data handling

For private reports use GitHub's **Report a vulnerability** option if enabled. Otherwise ask the maintainer for a private reporting channel in an issue without including details of the flaw, credentials or user data.

- Use a dedicated Discord bot account and a trusted, loopback-only OneBot service. The bridge is trusted to report identities accurately. Never expose its port to the internet.
- Keep secrets in the process environment or a local, access-restricted .env file. Protect the SQLite file, journal and backups. If credentials leak, revoke and rotate them before cleaning repository history.
- Pair only accounts you control. Anyone who obtains an unused code and has access on the other platform can link to your notes. Issue another code or use !unlink to invalidate your pending code.
- Long-term notes are plain text. Unlinking cannot revoke information already seen by a peer, a chat service or a model provider. A model response can be wrong. Treat messages and generated text as untrusted input.
- Keep images and speech disabled until you need them. Restrict user IDs and check API spending. Limit deployment to trusted communities. Do not use the service to store sensitive records.
