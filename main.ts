// main.ts — entry for make.fun news-image-20261126 (entry 3).
//
// The picture itself is drawn by paint.py at build time and shipped in this
// repository as entry.png. This program only carries it to the output path
// the grader reads, after proving the file is a whole, well-formed PNG:
// correct signature, 1024x1024 IHDR with sane method bytes, 8-bit truecolour
// data, every chunk CRC intact, at least one IDAT with real payload, IEND
// last, and at most 1 MiB. It prints the SHA-256 of the bytes it wrote so
// the two grader runs can be compared exactly, plus one line per chunk so
// a bad file is diagnosable from the log alone.
//
// Standard library only. No network, no clock, no environment secrets:
// the only environment value read is MAKEFUN_OUTPUT_DIR, a plain path.

import { createHash } from "node:crypto";
import { mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const PNG_SIGNATURE = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
const EXPECTED_WIDTH = 1024;
const EXPECTED_HEIGHT = 1024;
const EXPECTED_BIT_DEPTH = 8;
const EXPECTED_COLOUR_TYPE = 2;
const MAX_BYTES = 1048576;
const CHUNK_HEADER_SIZE = 8;
const CHUNK_CRC_SIZE = 4;
const CHUNK_OVERHEAD = CHUNK_HEADER_SIZE + CHUNK_CRC_SIZE;
const SOURCE_NAME = "entry.png";

const CRC_TABLE = buildCrcTable();

function buildCrcTable(): Uint32Array {
  const table = new Uint32Array(256);
  for (let n = 0; n < 256; n += 1) {
    let value = n;
    for (let k = 0; k < 8; k += 1) {
      const lowBit = value & 1;
      value = value >>> 1;
      if (lowBit === 1) {
        value = value ^ 0xedb88320;
      }
    }
    table[n] = value >>> 0;
  }
  return table;
}

function crc32(bytes: Buffer, start: number, end: number): number {
  let crc = 0xffffffff;
  for (let i = start; i < end; i += 1) {
    const index = (crc ^ bytes[i]) & 0xff;
    crc = (crc >>> 8) ^ CRC_TABLE[index];
  }
  return (crc ^ 0xffffffff) >>> 0;
}

function fail(message: string): never {
  throw new Error("entry.png rejected: " + message);
}

function checkSignature(bytes: Buffer): void {
  if (bytes.length < PNG_SIGNATURE.length) {
    fail("file shorter than the PNG signature");
  }
  for (let i = 0; i < PNG_SIGNATURE.length; i += 1) {
    if (bytes[i] !== PNG_SIGNATURE[i]) {
      fail("bad PNG signature at byte " + i);
    }
  }
}

function readUint32BE(bytes: Buffer, offset: number): number {
  return bytes.readUInt32BE(offset);
}

interface ChunkInfo {
  type: string;
  offset: number;
  dataLength: number;
}

interface PngInfo {
  width: number;
  height: number;
  bitDepth: number;
  colourType: number;
  interlace: number;
  idatBytes: number;
  chunks: ChunkInfo[];
}

function checkIhdr(bytes: Buffer, dataStart: number, dataLength: number): PngInfo {
  if (dataLength !== 13) {
    fail("IHDR length is " + dataLength + ", expected 13");
  }
  const width = readUint32BE(bytes, dataStart);
  const height = readUint32BE(bytes, dataStart + 4);
  const bitDepth = bytes[dataStart + 8];
  const colourType = bytes[dataStart + 9];
  const compression = bytes[dataStart + 10];
  const filter = bytes[dataStart + 11];
  const interlace = bytes[dataStart + 12];
  if (width !== EXPECTED_WIDTH) {
    fail("width is " + width + ", expected " + EXPECTED_WIDTH);
  }
  if (height !== EXPECTED_HEIGHT) {
    fail("height is " + height + ", expected " + EXPECTED_HEIGHT);
  }
  if (bitDepth !== EXPECTED_BIT_DEPTH) {
    fail("bit depth is " + bitDepth + ", expected " + EXPECTED_BIT_DEPTH);
  }
  if (colourType !== EXPECTED_COLOUR_TYPE) {
    fail("colour type is " + colourType + ", expected " + EXPECTED_COLOUR_TYPE + " (truecolour)");
  }
  if (compression !== 0) {
    fail("compression method byte is " + compression + ", expected 0");
  }
  if (filter !== 0) {
    fail("filter method byte is " + filter + ", expected 0");
  }
  if (interlace !== 0 && interlace !== 1) {
    fail("interlace byte is " + interlace + ", expected 0 or 1");
  }
  return { width, height, bitDepth, colourType, interlace, idatBytes: 0, chunks: [] };
}

function parseChunks(bytes: Buffer): PngInfo {
  checkSignature(bytes);
  if (bytes.length > MAX_BYTES) {
    fail("file is " + bytes.length + " bytes, over the 1 MiB cap");
  }
  const chunks: ChunkInfo[] = [];
  let offset = PNG_SIGNATURE.length;
  let info: PngInfo | undefined = undefined;
  let idatBytes = 0;
  let seenIhdr = false;
  let seenIdat = false;
  let seenIend = false;
  while (offset < bytes.length) {
    if (seenIend) {
      fail("bytes after the IEND chunk");
    }
    if (offset + CHUNK_OVERHEAD > bytes.length) {
      fail("truncated chunk header at offset " + offset);
    }
    const dataLength = readUint32BE(bytes, offset);
    const type = bytes.toString("latin1", offset + 4, offset + 8);
    const dataStart = offset + CHUNK_HEADER_SIZE;
    const dataEnd = dataStart + dataLength;
    if (dataEnd + CHUNK_CRC_SIZE > bytes.length) {
      fail("truncated chunk " + type + " at offset " + offset);
    }
    const storedCrc = readUint32BE(bytes, dataEnd);
    const actualCrc = crc32(bytes, offset + 4, dataEnd);
    if (storedCrc !== actualCrc) {
      fail("CRC mismatch in chunk " + type + " at offset " + offset);
    }
    chunks.push({ type, offset, dataLength });
    if (type === "IHDR") {
      if (seenIhdr) {
        fail("duplicate IHDR chunk");
      }
      if (chunks.length !== 1) {
        fail("IHDR is not the first chunk");
      }
      seenIhdr = true;
      info = checkIhdr(bytes, dataStart, dataLength);
    }
    if (type === "IDAT") {
      seenIdat = true;
      idatBytes += dataLength;
    }
    if (type === "IEND") {
      if (dataLength !== 0) {
        fail("IEND carries " + dataLength + " bytes, expected 0");
      }
      seenIend = true;
    }
    offset = dataEnd + CHUNK_CRC_SIZE;
  }
  if (info === undefined) {
    fail("no IHDR chunk");
  }
  if (!seenIdat) {
    fail("no IDAT chunk");
  }
  if (idatBytes === 0) {
    fail("IDAT chunks carry no image data");
  }
  if (!seenIend) {
    fail("no IEND chunk; file ends mid-stream");
  }
  if (offset !== bytes.length) {
    fail("chunk walk ended at offset " + offset + " of " + bytes.length + " bytes");
  }
  info.idatBytes = idatBytes;
  info.chunks = chunks;
  return info;
}

function chunkSummary(info: PngInfo): string {
  const parts: string[] = [];
  for (const chunk of info.chunks) {
    parts.push(chunk.type + ":" + chunk.dataLength);
  }
  return parts.join(" ");
}

function sha256Hex(bytes: Buffer): string {
  const hash = createHash("sha256");
  hash.update(bytes);
  return hash.digest("hex");
}

function sourcePath(): string {
  const here = dirname(fileURLToPath(import.meta.url));
  return join(here, SOURCE_NAME);
}

function outputDir(): string {
  const fromEnv = process.env.MAKEFUN_OUTPUT_DIR;
  if (fromEnv !== undefined && fromEnv !== "") {
    return fromEnv;
  }
  return "/output";
}

function run(): void {
  const source = sourcePath();
  const bytes = readFileSync(source);
  const info = parseChunks(bytes);
  const digest = sha256Hex(bytes);
  const dir = outputDir();
  mkdirSync(dir, { recursive: true });
  const target = join(dir, SOURCE_NAME);
  writeFileSync(target, bytes);
  const written = readFileSync(target);
  if (!written.equals(bytes)) {
    fail("bytes read back from " + target + " differ from the source");
  }
  console.log("wrote " + target);
  console.log("size " + bytes.length + " bytes");
  console.log("sha256 " + digest);
  console.log("image " + info.width + "x" + info.height + " bitDepth " + info.bitDepth + " colourType " + info.colourType + " interlace " + info.interlace);
  console.log("chunks " + info.chunks.length + " [" + chunkSummary(info) + "]");
  console.log("idat payload " + info.idatBytes + " bytes, IEND last");
}

try { run(); } catch (caughtError) {
  const message = caughtError instanceof Error ? caughtError.message : String(caughtError);
  console.error(message);
  process.exit(1);
}
