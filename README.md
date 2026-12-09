# CompressX

CompressX is a browser-based lossless compression application built with Python and Flask that demonstrates deterministic Huffman coding, interactive tree visualization, and a custom binary container format (`.cxh`).

No `heapq` or third-party Huffman library is used—the binary Min-Heap, tree builder, encoder, decoder, and `.cxh` container are implemented from scratch.

## Features

- **Custom Binary Min-Heap**: Deterministic greedy tree construction with monotonic tie-breaking.
- **Unicode & Raw Bytes Support**: Exact round-trip compression for ASCII, Bangla, accented text, emoji, and arbitrary binary files.
- **Compact `.cxh` v2 Container**: 9-byte fixed prefix with LEB128 varints and CRC32 integrity verification (backward-compatible with v1 `.cxh` files).
- **Information Theory & Benchmarks**: Calculates Shannon entropy, average bits per symbol, Huffman efficiency %, and compares output sizes against `zlib` and `gzip`.
- **Interactive D3.js Tree Visualizer**: Step-by-step merge playback, zoom/pan, node tooltips, and hover-to-highlight codeword paths (works 100% offline with local D3.js and local fonts).
- **Analytics & History**: Compression ratio trend chart, symbol frequency histogram, SQLite history with search, pagination, individual delete, clear-all, and automatic cleanup of old `.cxh` files.
- **Responsive Dark UI**: Designed for both desktop and mobile (`375px+`) viewports.

## Screenshots

Place application screenshots in [`screenshots/`](screenshots/):

- `screenshots/compressor.png` — Compressor workspace with entropy, zlib/gzip comparison, and `.cxh` decompression
- `screenshots/visualizer.png` — Interactive D3.js Huffman tree with merge playback and path highlighting
- `screenshots/analytics.png` — Compression ratio trend chart and symbol frequency histogram

## How Huffman Coding Works

1. **Frequency Analysis**: Counts occurrences of each Unicode code point (or raw byte) in $O(n)$ time.
2. **Min-Heap Tree Construction**: Inserts one leaf per unique symbol into a custom binary Min-Heap and repeatedly extracts and merges the two lowest-frequency nodes in $O(k \log k)$ time.
3. **Prefix-Free Code Generation**: Assigns `0` for left edges and `1` for right edges (`0` for single-symbol inputs).
4. **Encoding & Packaging**: Encodes the input into a prefix-free bitstream, packs bits MSB-first into bytes, and writes the `.cxh` header with CRC32 verification.

## `.cxh` Container Format Specification

CompressX defaults to **Format Version 2** while retaining full decoding support for **Version 1**.

### Version 2 (Compact Varint Format)

| Field | Size | Description |
|---|---|---|
| Magic | 3 bytes | ASCII `CXH` signature |
| Version | 1 byte | `2` |
| Flags | 1 byte | `1` = UTF-8 text, `2` = raw binary bytes |
| CRC32 | 4 bytes | Big-endian CRC32 checksum over header (with zeroed checksum) + body |
| Symbol Count | Varint | Number of unique symbols |
| Original Count | Varint | Number of original code points or bytes |
| Payload Bit Length | Varint | Exact number of meaningful bits in the payload |
| Frequency Table | Varint + bytes | `[symbol_len (varint), symbol_bytes, frequency (varint)]` per symbol |
| Packed Payload | Variable | MSB-first packed Huffman bitstream (`ceil(bit_len / 8)` bytes) |

### Version 1 (Legacy Fixed-Width Format)

Uses a 34-byte big-endian fixed header (`>3sBBIQIQBI`) followed by 2-byte symbol lengths and 64-bit frequencies. `parse_cxh()` automatically detects and decodes both v1 and v2 containers.

## Setup & Run

### Local (Windows / macOS / Linux)

```bash
git clone <your-repo-url>
cd compressx
python -m venv .venv

# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# macOS / Linux:
# source .venv/bin/activate

pip install -r requirements.txt
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

On Windows, you can also double-click `run.bat`.

### Docker

```bash
docker build -t compressx .
docker run -p 5000:5000 -e SECRET_KEY=change-me compressx
```

## Running Tests

```bash
pytest -q
```

## Project Structure

```text
.
├── .github/workflows/ci.yml   GitHub Actions pytest CI
├── app.py                     Flask application factory
├── config.py                  Environment & security configuration
├── database.py                SQLite schema & connection helper
├── Dockerfile                 Container image definition
├── LICENSE                    MIT License
├── requirements.txt           Python dependencies
├── huffman/
│   ├── analyzer.py            Entropy, efficiency, zlib/gzip benchmarks
│   ├── codes.py               Prefix-free code generation & validation
│   ├── container.py           .cxh v2 & v1 pack/unpack with CRC32
│   ├── decoder.py             Strict Huffman bitstream decoder
│   ├── encoder.py             Text-to-bitstream encoder
│   ├── frequency.py           Symbol frequency counter
│   ├── min_heap.py            Custom Node & binary Min-Heap (no heapq)
│   └── tree.py                Deterministic Huffman tree builder
├── routes/
│   ├── compression.py         /api/analyze, /api/compress, /api/compress-file, /api/visualize, /api/upload
│   ├── files.py               /api/decompress, /api/download, /api/history
│   └── main.py                Web page routes
├── static/
│   ├── css/                   fonts.css and responsive dark theme style.css
│   ├── fonts/                 Local Inter & JetBrains Mono .woff2 fonts
│   ├── js/                    app.js, compressor.js, visualizer.js, analytics.js
│   └── vendor/                Local d3.min.js
├── templates/                 Jinja2 HTML templates
├── screenshots/               App screenshots
└── tests/                     pytest unit & integration tests
```
