// Entry program for make.fun news-image-20261204.
// The broadsheet image is rendered ahead of time by tools/build_entry.py
// (the sandbox has no network and no Python); this program validates the
// committed entry.png against the bounty limits and copies it to the output.
import { copyFileSync, mkdirSync, readFileSync, chmodSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const LIMIT_BYTES = 1024 * 1024;

const repoDir = dirname(fileURLToPath(import.meta.url));
const imagePath = join(repoDir, 'entry.png');
const targetDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const targetPath = join(targetDir, 'entry.png');

const MAX_SIDE = 1024;
const PNG_MAGIC = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);

const bytes = readFileSync(imagePath);
if (bytes.length === 0 || bytes.length > LIMIT_BYTES) {
  throw new Error(`entry.png is ${bytes.length} bytes; allowed 1..${LIMIT_BYTES}`);
}
if (!bytes.subarray(0, 8).equals(PNG_MAGIC)) {
  throw new Error('entry.png does not start with the PNG signature');
}
// IHDR is always the first chunk: width and height are big-endian at offsets 16 and 20.
const width = bytes.readUInt32BE(16);
const height = bytes.readUInt32BE(20);
if (width > MAX_SIDE || height > MAX_SIDE) {
  throw new Error(`entry.png is ${width}x${height}; at most ${MAX_SIDE}x${MAX_SIDE} allowed`);
}

mkdirSync(targetDir, { recursive: true });
copyFileSync(imagePath, targetPath);
chmodSync(targetPath, 0o644);
console.log(`entry.png (${bytes.length} bytes) -> ${targetPath}`);
