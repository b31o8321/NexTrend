#!/usr/bin/env bash
# launchd wrapper for the Next.js frontend.
set -e
cd "$(dirname "$0")/.."
cd frontend
exec pnpm dev
