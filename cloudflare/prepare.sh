#!/bin/bash
# Assemble the Cloudflare upload directory from the committed static site (docs/).
# docs/grove.bin is ~46 MiB, above the 25 MiB per-file limit for Workers static assets,
# so it is split into <24 MB parts that cloudflare/worker.js streams back as /grove.bin.
set -eu
cd "$(dirname "$0")/.."
rm -rf cloudflare/public
mkdir -p cloudflare/public/__grove
cp -r docs/. cloudflare/public/
split -b 24000000 -d -a 2 cloudflare/public/grove.bin cloudflare/public/__grove/grove.bin.
rm cloudflare/public/grove.bin
ls -l cloudflare/public/__grove
