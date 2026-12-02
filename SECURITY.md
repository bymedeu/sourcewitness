# Security

This development preview is not hardened for hostile target execution. Use source-only mode for unfamiliar
repositories. The trusted runner enforces resources for launched commands; it is not a security sandbox.
Do not include credentials or confidential code in reports. Imported evidence is untrusted and may contain
Markdown, terminal escapes, secret values or private paths. Review and redact before sharing; there is no
automatic redaction guarantee. Do not render untrusted reports with privileged extensions.

Report vulnerabilities through the hosting repository's private vulnerability reporting facility when enabled.
If unavailable, contact the owner privately before publishing exploit details. No response SLA is promised.
