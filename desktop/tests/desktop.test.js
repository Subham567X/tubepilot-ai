const assert = require("assert");
const fs = require("fs");
const path = require("path");

const pkg = JSON.parse(fs.readFileSync(path.join(__dirname, "..", "package.json"), "utf-8"));
assert.strictEqual(pkg.name, "tubepilot-ai-desktop");
assert.strictEqual(pkg.version, "1.2.0");
assert.ok(fs.existsSync(path.join(__dirname, "..", "build", "icon.ico")), "Windows icon.ico missing");
assert.ok(fs.existsSync(path.join(__dirname, "..", "main.js")), "main.js missing");
assert.ok(fs.existsSync(path.join(__dirname, "..", "preload.js")), "preload.js missing");
assert.ok(fs.existsSync(path.join(__dirname, "..", "splash.html")), "splash.html missing");
assert.ok(fs.existsSync(path.join(__dirname, "..", "desktop-shell.html")), "desktop-shell.html missing");

// Verify preload never reads or leaks backend secrets
const preloadSrc = fs.readFileSync(path.join(__dirname, "..", "preload.js"), "utf-8");
assert.ok(!preloadSrc.includes("GOOGLE_CLIENT_SECRET"), "Secret reference found in preload.js");
assert.ok(!preloadSrc.includes("TOKEN_ENCRYPTION_KEY"), "Secret reference found in preload.js");

console.log("Desktop package & security smoke checks passed.");
