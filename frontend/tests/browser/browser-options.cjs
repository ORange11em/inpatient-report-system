// Use the project default on Windows or a local Chromium executable in CI.
exports.browserOptions = process.env.CHROMIUM_BIN
  ? { executablePath: process.env.CHROMIUM_BIN }
  : { channel: 'msedge' };

exports.widths = [360, 390, 768, 1024, 1280, 1440, 1920];
