// This view loads only in the isolated Grid worker. Hold the file open after
// writing real chart bytes until the command handles the signal and kills us.
import fs from "node:fs";
import path from "node:path";

const { openSync, writeSync } = fs;
let chart;
fs.openSync = (file, ...args) => {
  const fd = openSync(file, ...args);
  if (typeof file === "string" && path.basename(file) === "chart.mmd") chart = fd;
  return fd;
};
fs.writeSync = (fd, ...args) => {
  const written = writeSync(fd, ...args);
  if (fd === chart && written > 0) {
    writeSync(1, "W");
    Atomics.wait(new Int32Array(new SharedArrayBuffer(4)), 0, 0);
  }
  return written;
};
