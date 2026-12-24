"use strict";

const assert = require("node:assert/strict");
const path = require("node:path");

const plugin = require(path.join(
  __dirname,
  "..",
  ".github",
  "semantic-release-pre1.cjs"
));

const silentLogger = { log() {} };

function runVerify(context) {
  plugin.verifyRelease({}, { logger: silentLogger, ...context });
  return context;
}

function leftoverV1(fn) {
  assert.throws(fn, (err) => {
    assert.equal(err.code, "EPRE1_LEFTOVER_V1");
    assert.match(String(err.message), /pre-1\.0/);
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

const first = { logger: silentLogger };
plugin.verifyRelease({}, first);
assert.equal(first.nextRelease.version, "0.1.0");
assert.equal(first.nextRelease.type, "minor");
assert.equal(first.nextRelease.gitTag, "v0.1.0");
assert.equal(first.nextRelease.name, "v0.1.0");

const patch = runVerify({
  lastRelease: { version: "0.1.0" },
  nextRelease: { version: "0.1.1", type: "patch" },
});
assert.equal(patch.nextRelease.version, "0.1.1");
assert.equal(patch.nextRelease.gitTag, "v0.1.1");

const remapped = runVerify({
  lastRelease: { version: "0.2.0" },
  nextRelease: { version: "1.0.0", type: "minor" },
});
assert.equal(remapped.nextRelease.version, "0.3.0");
assert.equal(remapped.nextRelease.gitTag, "v0.3.0");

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

console.log("semantic-release-pre1 tests passed");
