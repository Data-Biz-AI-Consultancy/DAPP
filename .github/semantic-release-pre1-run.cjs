/**
 * Run semantic-release so the first DAPP production version is 0.1.0.
 *
 * Core semantic-release hardcodes FIRST_RELEASE = 1.0.0 when no vX.Y.Z tag
 * exists. Plugin hooks cannot rewrite that value: normalize.js cloneDeep()s
 * the context before verifyRelease. This runner patches FIRST_RELEASE to
 * 0.1.0 in the pinned install, then starts semantic-release.
 */

"use strict";

const fs = require("node:fs");
const path = require("node:path");
const { pathToFileURL } = require("node:url");

const FIRST_PRE1_VERSION = "0.1.0";
const TOOLCHAIN_DIR = path.join(__dirname, "semantic-release");

function resolveSemanticReleasePackageJson() {
  return require.resolve("semantic-release/package.json", {
    paths: [TOOLCHAIN_DIR, path.join(__dirname, "..")],
  });
}

function resolveConstantsPath() {
  return path.join(
    path.dirname(resolveSemanticReleasePackageJson()),
    "lib",
    "definitions",
    "constants.js"
  );
}

function patchFirstRelease(constantsPath = resolveConstantsPath()) {
  const source = fs.readFileSync(constantsPath, "utf8");
  const already = new RegExp(
    `FIRST_RELEASE\\s*=\\s*["']${FIRST_PRE1_VERSION.replace(/\./g, "\\.")}["']`
  );
  if (already.test(source)) {
    return constantsPath;
  }
  const patched = source.replace(
    /FIRST_RELEASE\s*=\s*["']1\.0\.0["']/,
    `FIRST_RELEASE = "${FIRST_PRE1_VERSION}"`
  );
  if (patched === source) {
    throw new Error(
      `Could not patch FIRST_RELEASE to ${FIRST_PRE1_VERSION} in ${constantsPath}`
    );
  }
  fs.writeFileSync(constantsPath, patched);
  return constantsPath;
}

function writeGithubOutputs(result) {
  const outputPath = process.env.GITHUB_OUTPUT;
  if (!outputPath) {
    return;
  }
  const lines = [];
  if (!result || !result.nextRelease) {
    lines.push("new_release_published=false");
    lines.push("new_release_version=");
    lines.push("new_release_git_tag=");
  } else {
    const version = result.nextRelease.version || "";
    const gitTag = result.nextRelease.gitTag || "";
    if (!/^0\.\d+\.\d+$/.test(version)) {
      throw new Error(
        `DAPP pre-1.0 refused published version ${version || "none"}`
      );
    }
    lines.push("new_release_published=true");
    lines.push(`new_release_version=${version}`);
    lines.push(`new_release_git_tag=${gitTag}`);
  }
  fs.appendFileSync(outputPath, `${lines.join("\n")}\n`);
}

async function loadSemanticRelease() {
  const entry = require.resolve("semantic-release", {
    paths: [TOOLCHAIN_DIR, path.join(__dirname, "..")],
  });
  const mod = await import(pathToFileURL(entry).href);
  return mod.default;
}

async function runSemanticRelease(cliOptions = {}) {
  patchFirstRelease();
  const semanticRelease = await loadSemanticRelease();
  return semanticRelease(cliOptions, { cwd: process.cwd() });
}

async function main() {
  const dryRun = process.argv.includes("--dry-run");
  const noCi = process.argv.includes("--no-ci");
  const result = await runSemanticRelease({
    ...(dryRun ? { dryRun: true } : {}),
    ...(noCi ? { noCi: true } : {}),
  });
  writeGithubOutputs(result);
  if (result && result.nextRelease) {
    process.stdout.write(
      `DAPP pre-1.0 semantic-release next version ${result.nextRelease.version}\n`
    );
  }
}

module.exports = {
  FIRST_PRE1_VERSION,
  TOOLCHAIN_DIR,
  patchFirstRelease,
  resolveConstantsPath,
  runSemanticRelease,
};

if (require.main === module) {
  main().catch((err) => {
    console.error(err);
    process.exit(1);
  });
}
