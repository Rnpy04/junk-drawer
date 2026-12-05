# Security Policy

## Reporting a vulnerability

Please do not post credentials, tokens, personal data, or exploit details in a
public issue. Open a private security advisory on GitHub for this repository,
or contact the repository owner privately through GitHub.

Include the affected path, a concise reproduction, potential impact, and any
safe mitigation you identified. Acknowledgement and remediation depend on the
scope and reproducibility of the report.

## Security expectations

- Browser tools must keep user data in the browser unless the feature clearly
  says otherwise.
- New integrations must load credentials from the environment or a local,
  ignored configuration file.
- File-changing tools should make their effects clear before execution.
