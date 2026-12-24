"use strict";

const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const plugin = require(path.join(
  __dirname,
  "..",
  ".github",
  "semantic-release-pre1.cjs"
));
const runner = require(path.join(
  __dirname,
  "..",
  ".github",
  "semantic-release-pre1-run.cjs"
));

const silentLogger = { log() {} };

/**
 * semantic-release lib/plugins/normalize.js cloneDeep()s context before
 * calling verifyRelease. Mutating the hook argument never reaches later steps.
 */
function invokeVerifyReleaseLikeSemanticRelease(context) {
  const cloned = structuredClone({
    lastRelease: context.lastRelease,
    nextRelease: context.nextRelease,
  });
  cloned.logger = context.logger || silentLogger;
  plugin.verifyRelease({}, cloned);
  return cloned;
}

function leftoverV1(fn) {
  assert.throws(fn, (err) => {
    assert.equal(err.code, "EPRE1_LEFTOVER_V1");
    assert.match(String(err.message), /pre-1\.0/);
    return true;
  });
}

function refusedVersion(fn) {
  assert.throws(fn, (err) => {
    assert.equal(err.code, "EPRE1_VERSION");
    assert.match(String(err.message), /cloneDeep/);
    return true;
  });
}

assert.equal(plugin.parseVersion(null), null);
assert.equal(plugin.parseVersion(""), null);
assert.equal(plugin.parseVersion("nope"), null);
assert.deepEqual(plugin.parseVersion("v0.1.0"), {
  major: 0,
  minor: 1,
  patch: 0,
});
assert.deepEqual(plugin.parseVersion("1.4.0"), {
  major: 1,
  minor: 4,
  patch: 0,
});

assert.deepEqual(
  plugin.resolvePre1Version({
    lastVersion: null,
    proposedVersion: "1.0.0",
    releaseType: "major",
  }),
  { version: "0.1.0", type: "minor", reason: "first-0x-release" }
);

assert.deepEqual(
  plugin.resolvePre1Version({
    lastVersion: "",
    proposedVersion: null,
    releaseType: null,
  }),
  { version: "0.1.0", type: "minor", reason: "first-0x-release" }
);

assert.deepEqual(
  plugin.resolvePre1Version({
    lastVersion: "0.1.0",
    proposedVersion: "0.1.1",
    releaseType: "patch",
  }),
  { version: "0.1.1", type: "patch", reason: "keep-proposed-0x" }
);

assert.deepEqual(
  plugin.resolvePre1Version({
    lastVersion: "0.1.0",
    proposedVersion: "0.2.0",
    releaseType: "minor",
  }),
  { version: "0.2.0", type: "minor", reason: "keep-proposed-0x" }
);

assert.deepEqual(
  plugin.resolvePre1Version({
    lastVersion: "v0.3.2",
    proposedVersion: "1.0.0",
    releaseType: "major",
  }),
  { version: "0.4.0", type: "minor", reason: "remap-off-1x" }
);

assert.deepEqual(
  plugin.resolvePre1Version({
    lastVersion: "0.3.2",
    proposedVersion: "1.0.0",
    releaseType: "patch",
  }),
  { version: "0.3.3", type: "patch", reason: "remap-off-1x" }
);

leftoverV1(() =>
  plugin.resolvePre1Version({
    lastVersion: "1.4.0",
    proposedVersion: "1.5.0",
    releaseType: "minor",
  })
);
leftoverV1(() =>
  plugin.resolvePre1Version({
    lastVersion: "v1.0.0",
    proposedVersion: "0.1.0",
    releaseType: "minor",
  })
);
leftoverV1(() =>
  plugin.resolvePre1Version({
    lastVersion: "2.0.0",
    proposedVersion: "2.0.1",
    releaseType: "patch",
  })
);

const firstCore = {
  logger: silentLogger,
  lastRelease: {},
  nextRelease: { version: "1.0.0", type: "minor", gitTag: "v1.0.0", name: "v1.0.0" },
};
refusedVersion(() => invokeVerifyReleaseLikeSemanticRelease(firstCore));
assert.equal(
  firstCore.nextRelease.version,
  "1.0.0",
  "cloned verifyRelease must not be treated as rewriting the caller version"
);

const firstPatched = {
  logger: silentLogger,
  lastRelease: {},
  nextRelease: { version: "0.1.0", type: "minor", gitTag: "v0.1.0", name: "v0.1.0" },
};
invokeVerifyReleaseLikeSemanticRelease(firstPatched);
assert.equal(firstPatched.nextRelease.version, "0.1.0");

const patch = {
  logger: silentLogger,
  lastRelease: { version: "0.1.0" },
  nextRelease: { version: "0.1.1", type: "patch" },
};
invokeVerifyReleaseLikeSemanticRelease(patch);
assert.equal(patch.nextRelease.version, "0.1.1");

const majorJump = {
  logger: silentLogger,
  lastRelease: { version: "0.2.0" },
  nextRelease: { version: "1.0.0", type: "minor" },
};
refusedVersion(() => invokeVerifyReleaseLikeSemanticRelease(majorJump));
assert.equal(majorJump.nextRelease.version, "1.0.0");

leftoverV1(() =>
  plugin.verifyRelease(
    {},
    {
      logger: silentLogger,
      lastRelease: { version: "1.4.0" },
      nextRelease: { version: "1.5.0", type: "minor" },
    }
  )
);

const constantsPath = runner.resolveConstantsPath();
const beforePatch = fs.readFileSync(constantsPath, "utf8");
fs.writeFileSync(
  constantsPath,
  beforePatch.replace(
    /FIRST_RELEASE\s*=\s*["'][^"']+["']/,
    'FIRST_RELEASE = "1.0.0"'
  )
);
runner.patchFirstRelease(constantsPath);
const afterPatch = fs.readFileSync(constantsPath, "utf8");
assert.match(afterPatch, /FIRST_RELEASE\s*=\s*["']0\.1\.0["']/);
assert.doesNotMatch(afterPatch, /FIRST_RELEASE\s*=\s*["']1\.0\.0["']/);
runner.patchFirstRelease(constantsPath);
fs.writeFileSync(constantsPath, beforePatch);

const tmp = fs.mkdtempSync(path.join(os.tmpdir(), "dapp-pre1-"));
fs.writeFileSync(
  path.join(tmp, "constants.js"),
  'export const FIRST_RELEASE = "1.0.0";\n'
);
runner.patchFirstRelease(path.join(tmp, "constants.js"));
assert.match(
  fs.readFileSync(path.join(tmp, "constants.js"), "utf8"),
  /FIRST_RELEASE = "0.1.0"/
);

console.log("semantic-release-pre1 tests passed");
