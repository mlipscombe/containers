#!/bin/sh

set -eu

mkdir -p /config

node - "${1:-}" <<'EOF'
const fs = require("fs");

const remoteApiUrl =
  (process.env.REMOTE_API_URL || process.env.NEXT_PUBLIC_API_URL || "").trim();

if (remoteApiUrl) {
  const manifestPath = "/app/apps/web/.next/routes-manifest.json";
  const manifest = JSON.parse(fs.readFileSync(manifestPath, "utf8"));
  // Next.js also uses these build-time routes for WebSocket upgrades.
  const backend = "http://backend:8080";
  const required = new Set(["/api/:path*", "/ws", "/auth/:path*", "/health"]);

  const rewriteGroups = Array.isArray(manifest.rewrites)
    ? { all: manifest.rewrites }
    : manifest.rewrites || {};

  for (const rewrites of Object.values(rewriteGroups)) {
    if (!Array.isArray(rewrites)) continue;

    for (const rewrite of rewrites) {
      if (rewrite.destination?.startsWith(backend + "/")) {
        rewrite.destination = remoteApiUrl.replace(/\/+$/, "") + rewrite.destination.slice(backend.length);
        required.delete(rewrite.source);
      }
    }
  }

  const missing = [...required];
  if (missing.length > 0) {
    throw new Error(
      `Unable to apply REMOTE_API_URL: missing expected rewrite(s): ${missing.join(", ")}`,
    );
  }

  if (process.argv[2] === "--check-rewrites") process.exit(0);
  fs.writeFileSync(manifestPath, `${JSON.stringify(manifest, null, 2)}\n`);
}
EOF

[ "${1:-}" != "--check-rewrites" ] || exit 0
exec node apps/web/server.js
