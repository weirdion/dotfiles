#!/usr/bin/env bash
# Tests install and uninstall in a disposable container. Only tracked files go in, as they are in
# the working tree, and nothing from the home folder is mounted.
# Arguments go to unittest, for example: test/install-docker.sh -k existing
set -o errexit -o nounset -o pipefail

cd "$(dirname "${BASH_SOURCE[0]}")/.."

# GPG is optional, so everything also runs on a machine without it.
for target in with-gpg without-gpg; do
  echo "=== $target"
  image="dotfiles-install-test:$target"
  docker build --quiet --target "$target" --tag "$image" test/docker > /dev/null
  # COPYFILE_DISABLE and --no-xattrs keep macOS file attributes out of the archive.
  git ls-files -z |
    COPYFILE_DISABLE=1 tar --no-xattrs --null --files-from - --create --file - |
    docker run --rm --interactive --cap-drop ALL --security-opt no-new-privileges "$image" \
      sh -c 'mkdir src && tar -x -C src -f - && exec python3 src/test/test_install.py "$@"' sh "$@"
done
