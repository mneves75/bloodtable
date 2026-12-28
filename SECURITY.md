# Reporting a security issue

Please [send a private report to the BloodTable maintainer](https://github.com/mneves75/bloodtable/security/advisories/new). Include the release tag, operating system, file format, command or tool name, expected result and observed behavior. Share a minimal synthetic example. Keep real datasets, private paths and credentials out of the report.

The maintainer reviews reports against the latest release, checks the affected versions, and coordinates a fix and disclosure with the reporter. Use the latest signed macOS release for normal use.

## Local data boundary

BloodTable reads files under the privileges of the process that starts it. MCP uses standard input and output. Setting a root restricts file selection. It cannot isolate data from another process that can already replace its parent directories. Share a dedicated, trusted directory with an MCP client. Keep writable input directories separate from release artifacts. The client decides what happens to tool results, including whether to send them elsewhere.

## Release incident procedure

Use a locked, encrypted signing host. If a release device or publishing credential is lost, the maintainer should suspend publishing, revoke affected GitHub sessions and keys, and review repository, release and Apple submission logs from a trusted device. Revoke a compromised signing certificate with Apple. Confirm the affected versions and notify users through a security advisory. Rebuild from a verified commit, sign with a valid replacement identity, and verify the published archive and checksum before resuming. Preserve previously published tag history.
