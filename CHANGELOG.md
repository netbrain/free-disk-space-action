# v0.0.2

- Support GitHub-hosted Ubuntu 22.04, 24.04 and 26.04 runners.
- Purge installed packages with apt-get instead of installing aptitude and requesting packages that may no longer exist.
- Handle both Google Cloud package names and versioned Fortran, PHP, MySQL and .NET packages.
- Remove the hosted tool cache at its fixed runner path, without relying on the legacy AGENT_TOOLSDIRECTORY variable.
- Keep system development libraries rather than purging them directly.
- Clean unused Docker images without failing on an empty image list.
- Show cleanup errors and report available disk space before and after cleanup.
- Test all three Ubuntu runner versions before publishing the release.

Fixes https://github.com/netbrain/free-disk-space-action/issues/1.
