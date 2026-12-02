#!/usr/bin/env bash
set -euo pipefail

detect_distro() {
  source /etc/os-release
  if [[ "$ID_LIKE" == "fedora" || "$ID" == "fedora" ]]; then
    PKG=dnf
  elif [[ "$ID_LIKE" == "debian" || "$ID" == "ubuntu" || "$ID" == "kali" ]]; then
    PKG=apt
  elif [[ "$ID_LIKE" == "arch" || "$ID" == "arch" ]]; then
    PKG=pacman
  elif [[ "$ID_LIKE" == "suse" || "$ID" == "suse" ]]; then
    PKG=zypper
  elif [[ "$ID" == "alpine" ]]; then
    PKG=apk
  else
    echo "Unsupported distribution"
    exit 1
  fi
}

# Call the detect_distro function
detect_distro