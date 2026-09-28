# Free Disk Space GitHub Action

This GitHub Action is designed to free up disk space on GitHub-hosted Ubuntu runners by performing a series of cleanup operations. It removes docker images, preinstalled toolchains and SDKs, and purges large apt packages. Disk usage is printed before and after, along with how much space was freed.

## Usage

To use this action in your GitHub workflow, add the following step before anything that needs the space:

```yaml
steps:
  - name: Free it!
    uses: netbrain/free-disk-space-action@v0.1.0
```

## What gets removed

- All docker images
- .NET, Android SDK, Haskell (GHC/ghcup), PowerShell, Swift, Java (JVMs), Boost, Julia, Miniconda, Chromium, Azure CLI, and the hosted tool cache (`$AGENT_TOOLSDIRECTORY`)
- Packages such as browsers (Chrome, Firefox, Edge), Google Cloud CLI, Azure CLI, MySQL, PHP, PostgreSQL client, MongoDB, Mono and ImageMagick

Packages that aren't installed on the runner image are skipped, so the action works across `ubuntu-22.04` and `ubuntu-24.04`. If a later step in your job depends on one of these tools, don't use this action in that job.
