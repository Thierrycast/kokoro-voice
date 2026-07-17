# Security Policy

## Supported Versions

Security fixes are applied to the latest release.

| Version | Supported |
| ------- | --------- |
| 0.2.x   | Yes       |
| 0.1.x   | No        |

## Reporting a Vulnerability

Do not open a public issue for a vulnerability. Use GitHub's private vulnerability reporting for this repository and
include:

- the affected command, endpoint, or file;
- reproduction steps;
- expected and observed behavior;
- platform and version information;
- impact and any suggested mitigation.

Avoid including selected text, generated audio, authentication tokens, runtime logs with private paths, or other personal
data unless it is essential to reproduce the issue.

## Security Model

- Speech generation is local and does not require an API key.
- The HTTP runtime binds to `127.0.0.1` and requires a random per-installation bearer token.
- Request and text sizes are bounded.
- Model downloads require HTTPS and pinned SHA-256 checksums.
- Runtime packages are installed in an extension-owned virtual environment.
- Generated audio is stored only in the extension support directory.

## Residual Risks

A process already running as the same operating-system user can read the extension support directory, including the local
token and generated audio. The token is designed primarily to block browser-origin and unrelated unauthenticated calls;
it is not a security boundary against a compromised user account.
