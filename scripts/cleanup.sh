#!/usr/bin/env bash
set -euo pipefail

if [[ ${RUNNER_OS:-} != Linux ]]; then
  echo '::error::This action requires a GitHub-hosted Ubuntu runner.'
  exit 1
fi

available_bytes() {
  df -B1 --output=avail / | awk 'NR == 2 {print $1}'
}

before=$(available_bytes)
echo "Available before cleanup: $before bytes"

# Query installed packages so renamed or missing packages cannot abort the purge.
installed_packages=$(dpkg-query -W -f='${binary:Package}\t${db:Status-Status}\n')
packages=()
while IFS=$'\t' read -r package status; do
  [[ $status == installed ]] || continue
  case ${package%%:*} in
    aria2|ansible|ansible-*|azure-cli|shellcheck|rpm|xorriso|zsync|\
    esl-erlang|firefox|gfortran|gfortran-*|google-chrome-stable|\
    google-cloud-sdk|google-cloud-sdk-*|google-cloud-cli|google-cloud-cli-*|\
    imagemagick|imagemagick-*|ant|ant-optional|kubectl|mercurial|\
    mono-*|yarn|chrpath|snmp|pollinate|postgresql-client|postgresql-client-*|\
    powershell|ruby-full|sphinxsearch|subversion|mongodb-org|mongodb-org-*|\
    microsoft-edge-stable|mysql-*|php*|dotnet-*|aspnetcore-*|netstandard-targeting-pack-*)
      packages+=("$package")
      ;;
  esac
done <<< "$installed_packages"

if ((${#packages[@]})); then
  sudo apt-get purge -y -- "${packages[@]}"
fi
sudo apt-get autoremove -y
sudo apt-get clean

# Keep package files intact until their maintainer scripts have finished.
sudo rm -rf -- \
  /usr/share/dotnet /usr/local/lib/android /opt/ghc \
  /usr/local/share/powershell /usr/share/swift /usr/local/.ghcup \
  /usr/lib/jvm /usr/local/share/boost /opt/hostedtoolcache

if command -v docker >/dev/null 2>&1; then
  if ! sudo docker image prune --all --force; then
    echo '::warning::Docker image cleanup failed; other cleanup completed.'
  fi
fi

after=$(available_bytes)
echo "Available after cleanup: $after bytes"
echo "Freed $((after - before)) bytes"

if [[ -n ${GITHUB_STEP_SUMMARY:-} ]]; then
  {
    echo '## Free disk space'
    echo
    echo '| Before (bytes) | After (bytes) | Freed (bytes) |'
    echo '| ---: | ---: | ---: |'
    echo "| $before | $after | $((after - before)) |"
  } >> "$GITHUB_STEP_SUMMARY"
fi
