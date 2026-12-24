/**
 * Keep DAPP production versions on the pre-1.0 (0.x) line.
 *
 * semantic-release last-release detection uses git tags matching tagFormat
 * (`v${version}`) that are reachable from the release branch. It does not
 * read pyproject.toml, CHANGELOG.md, GitHub Release titles after the tag is
 * gone, or GHCR image tags.
 *
 * After historical v1.* tags are deleted, core semantic-release would treat
 * the repository as never released and publish FIRST_RELEASE (1.0.0).
 * semantic-release also cloneDeep()s the plugin context, so mutating
 * context.nextRelease in verifyRelease only changes a throwaway copy. The
 * Release runner patches FIRST_RELEASE to 0.1.0; this plugin then refuses
 * any next version that is not the resolved 0.x value.
 *
 * Graduating to 1.0.0 is a deliberate config change: remove this plugin,
 * the FIRST_RELEASE patch, and the Release workflow leftover-tag guard.
 */

"use strict";

function parseVersion(raw) {
  if (raw == null || raw === "") {
    return null;
  }
  const match = String(raw)
    .trim()
    .replace(/^v/i, "")
    .match(/^(\d+)\.(\d+)\.(\d+)/);
  if (!match) {
    return null;
  }
  return {
    major: Number(match[1]),
    minor: Number(match[2]),
    patch: Number(match[3]),
  };
}

function formatVersion(parts) {
  return `${parts.major}.${parts.minor}.${parts.patch}`;
}

function bump(parts, type) {
  if (type === "major" || type === "minor") {
    return { major: parts.major, minor: parts.minor + 1, patch: 0 };
  }
  return { major: parts.major, minor: parts.minor, patch: parts.patch + 1 };
}

/**
 * Decide the next published version for the pre-1.0 line.
 * Exported for local sanity checks.
 */
function resolvePre1Version({ lastVersion, proposedVersion, releaseType }) {
  const last = parseVersion(lastVersion);

  if (last && last.major >= 1) {
    const err = new Error(
      `DAPP is pre-1.0; leftover last release ${lastVersion} is still on the 1.x line. ` +
        "Delete remaining v1.* git tags and GitHub Releases, then re-run Release. " +
        "Last-release detection uses git tags matching vX.Y.Z, not pyproject.toml or GHCR."
    );
    err.code = "EPRE1_LEFTOVER_V1";
    throw err;
  }

  if (!last || last.major !== 0) {
    return { version: "0.1.0", type: "minor", reason: "first-0x-release" };
  }

  const proposed = parseVersion(proposedVersion);
  if (proposed && proposed.major === 0) {
    return {
      version: formatVersion(proposed),
      type: releaseType || "patch",
      reason: "keep-proposed-0x",
    };
  }

  const remapped = bump(last, releaseType === "patch" ? "patch" : "minor");
  return {
    version: formatVersion(remapped),
    type: releaseType === "patch" ? "patch" : "minor",
    reason: "remap-off-1x",
  };
}

function verifyRelease(_pluginConfig, context) {
  const logger = context.logger || console;
  const lastVersion =
    context.lastRelease && context.lastRelease.version
      ? context.lastRelease.version
      : null;
  const proposedVersion =
    context.nextRelease && context.nextRelease.version
      ? context.nextRelease.version
      : null;
  const releaseType =
    context.nextRelease && context.nextRelease.type
      ? context.nextRelease.type
      : null;

  const resolved = resolvePre1Version({
    lastVersion,
    proposedVersion,
    releaseType,
  });

  if (proposedVersion !== resolved.version) {
    const err = new Error(
      `DAPP pre-1.0 expected next version ${resolved.version} but semantic-release proposed ` +
        `${proposedVersion || "none"} (last=${lastVersion || "none"}, reason=${resolved.reason}). ` +
        "semantic-release cloneDeep()s plugin context, so verifyRelease cannot rewrite the " +
        "version used by later steps. The Release runner must make core emit the 0.x version " +
        "(first release 0.1.0)."
    );
    err.code = "EPRE1_VERSION";
    throw err;
  }

  logger.log(
    "DAPP pre-1.0: keeping next version %s (last=%s)",
    resolved.version,
    lastVersion || "none"
  );

  const published = parseVersion(proposedVersion);
  if (!published || published.major !== 0) {
    throw new Error(`DAPP pre-1.0 refused next version ${proposedVersion}`);
  }
}

module.exports = {
  verifyRelease,
  resolvePre1Version,
  parseVersion,
};
