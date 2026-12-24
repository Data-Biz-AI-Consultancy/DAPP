"use strict";

/**
 * Drive the same semantic-release hook path production uses:
 * cloneDeep(context) -> plugin.verifyRelease -> later plugin sees nextRelease.
 * A log-only remap is not enough; the recorder plugin writes the version that
 * later steps actually receive.
 *
 * Each dry-run is a fresh Node process so FIRST_RELEASE is read after the
 * optional patch. ESM caches the constant for the life of the process.
 */

const assert = require("node:assert/strict");
const { execFileSync, spawnSync } = require("node:child_process");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const ROOT = path.join(__dirname, "..");
const RUNNER = path.join(ROOT, ".github", "semantic-release-pre1-run.cjs");
const runner = require(RUNNER);

function git(cwd, args) {
  execFileSync(
    "git",
    ["-c", "user.name=dapp-test", "-c", "user.email=dapp-test@example.com", ...args],
    { cwd, stdio: "pipe" }
  );
}

function writeFixture(dir) {
  const src = path.join(dir, "src");
  const bare = path.join(dir, "origin.git");
  const work = path.join(dir, "work");
  fs.mkdirSync(src, { recursive: true });
  fs.copyFileSync(
    path.join(ROOT, ".github", "semantic-release-pre1.cjs"),
    path.join(src, "semantic-release-pre1.cjs")
  );
  fs.writeFileSync(
    path.join(src, "record-next-version.cjs"),
    `"use strict";
const fs = require("node:fs");
function verifyRelease(_cfg, context) {
  const sink = process.env.DAPP_PRE1_VERSION_SINK;
  if (!sink) {
    throw new Error("DAPP_PRE1_VERSION_SINK is required");
  }
  fs.writeFileSync(sink, String(context.nextRelease && context.nextRelease.version));
}
module.exports = { verifyRelease };
`
  );
  fs.writeFileSync(
    path.join(src, ".releaserc.json"),
    JSON.stringify(
      {
        tagFormat: "v${version}",
        branches: ["main"],
        repositoryUrl: bare,
        plugins: [
          "./semantic-release-pre1.cjs",
          "./record-next-version.cjs",
          [
            "@semantic-release/commit-analyzer",
            {
              preset: "angular",
              releaseRules: [{ breaking: true, release: "minor" }],
            },
          ],
        ],
      },
      null,
      2
    ) + "\n"
  );
  git(src, ["init", "-b", "main"]);
  git(src, ["add", "."]);
  git(src, ["commit", "-m", "chore: init"]);
  fs.writeFileSync(path.join(src, "feature.txt"), "ship\n");
  git(src, ["add", "feature.txt"]);
  git(src, ["commit", "-m", "feat: first pre-1.0 cut"]);
  execFileSync("git", ["clone", "--bare", src, bare], { stdio: "pipe" });
  execFileSync("git", ["clone", "-b", "main", bare, work], { stdio: "pipe" });
  return work;
}

function dryRunVersion({ patchFirstRelease }) {
  const dir = fs.mkdtempSync(path.join(os.tmpdir(), "dapp-sr-"));
  const sink = path.join(dir, "seen-version.txt");
  const work = writeFixture(dir);
  const child = `
    const { pathToFileURL } = require("node:url");
    const runner = require(${JSON.stringify(RUNNER)});
    (async () => {
      if (${patchFirstRelease ? "true" : "false"}) {
        runner.patchFirstRelease();
      }
      const entry = require.resolve("semantic-release", {
        paths: [runner.TOOLCHAIN_DIR, ${JSON.stringify(ROOT)}],
      });
      const semanticRelease = (await import(pathToFileURL(entry).href)).default;
      const result = await semanticRelease(
        { dryRun: true, noCi: true },
        { cwd: process.cwd() }
      );
      if (result && result.nextRelease) {
        process.stdout.write("NEXT_VERSION=" + result.nextRelease.version + "\\n");
      }
    })().catch((err) => {
      console.error(err);
      process.exit(1);
    });
  `;
  const env = { ...process.env, DAPP_PRE1_VERSION_SINK: sink };
  for (const key of Object.keys(env)) {
    if (
      key === "CI" ||
      key.startsWith("GITHUB_") ||
      key.startsWith("RUNNER_")
    ) {
      delete env[key];
    }
  }
  const ran = spawnSync(process.execPath, ["-e", child], {
    cwd: work,
    encoding: "utf8",
    env,
  });
  return {
    status: ran.status,
    stdout: ran.stdout || "",
    stderr: ran.stderr || "",
    recorded: fs.existsSync(sink) ? fs.readFileSync(sink, "utf8") : "",
  };
}

function main() {
  const constantsPath = runner.resolveConstantsPath();
  const originalConstants = fs.readFileSync(constantsPath, "utf8");
  try {
    fs.writeFileSync(
      constantsPath,
      originalConstants.replace(
        /FIRST_RELEASE\s*=\s*["'][^"']+["']/,
        'FIRST_RELEASE = "1.0.0"'
      )
    );

    const unpatched = dryRunVersion({ patchFirstRelease: false });
    assert.notEqual(unpatched.status, 0, unpatched.stdout + unpatched.stderr);
    assert.match(
      unpatched.stdout + unpatched.stderr,
      /0\.1\.0|pre-1\.0|EPRE1_VERSION/
    );

    const patched = dryRunVersion({ patchFirstRelease: true });
    assert.equal(patched.status, 0, patched.stdout + patched.stderr);
    assert.match(patched.stdout, /NEXT_VERSION=0\.1\.0/);
    assert.equal(
      patched.recorded,
      "0.1.0",
      "later semantic-release plugins must observe 0.1.0, not a log-only remap"
    );
  } finally {
    fs.writeFileSync(constantsPath, originalConstants);
  }

  console.log("semantic-release-pre1 integration tests passed");
}

main();
