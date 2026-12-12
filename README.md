# Free Disk Space GitHub Action

This GitHub Action frees disk space by removing preinstalled tools, packages and unused Docker images from GitHub-hosted Ubuntu runners.

## Prerequisites

Use a GitHub-hosted `ubuntu-24.04`, `ubuntu-26.04` or `ubuntu-latest` runner. Both pinned versions are tested in CI. Self-hosted runners, ARM runners, macOS and Windows are not supported.

GitHub retires the `ubuntu-22.04` runner on April 17, 2027 ([actions/runner-images#14254](https://github.com/actions/runner-images/issues/14254)). Keep using `v0.0.1` on 22.04 until then.

**Cleanup is destructive.** It removes Android, Java, .NET, Haskell, Swift, PowerShell, Boost and the hosted tool cache, plus installed packages such as browsers, cloud CLIs, MySQL and PHP. Run it before installing tools or starting containers your build needs. Do not use it if your build relies on those preinstalled tools.

## Quickstart

```yaml
jobs:
  build:
    runs-on: ubuntu-26.04
    steps:
      - name: Free disk space
        uses: netbrain/free-disk-space-action@v0.0.2
      # Check out your code and install any required tools after cleanup.
```

## FAQ

### What changed for Ubuntu 26.04?

Cleanup selects installed packages instead of requesting a fixed list from aptitude. This handles renamed Google Cloud packages and versioned packages across Ubuntu releases without downloading another package manager. The hosted tool cache is removed at `/opt/hostedtoolcache` rather than through the legacy `AGENT_TOOLSDIRECTORY` variable.

### How much space does it free?

It depends on the runner image. The action writes before, after and freed byte counts to the log and job summary. Package and directory cleanup failures fail the step; Docker cleanup failures produce a warning.

### How do I test changes?

```sh
python3 -m unittest discover -s tests -v
shellcheck scripts/cleanup.sh
```

The unit tests mock privileged commands and do not clean the local machine. CI runs the actual action twice on each supported Ubuntu version and checks that the first run frees space.

### How are versions published?

Update `VERSION`, `CHANGELOG.md` and the usage example in a PR. After merge to `main`, CI publishes the matching immutable version tag and GitHub release only after the unit tests and both runner jobs pass. Tags are not published from PR branches.

PRs are welcome.
