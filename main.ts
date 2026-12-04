import { chmodSync, copyFileSync, mkdirSync, statSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';

const MAX_BYTES = 1_048_576;

const here = dirname(fileURLToPath(import.meta.url));
const sourcePath = join(here, 'entry.png');
const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? '/output';
const destPath = join(outDir, 'entry.png');

const size = statSync(sourcePath).size;
if (size === 0 || size > MAX_BYTES) {
  throw new Error(`entry.png size ${size} bytes is outside 1..${MAX_BYTES}`);
}

mkdirSync(outDir, { recursive: true });
copyFileSync(sourcePath, destPath);
chmodSync(destPath, 0o644);
