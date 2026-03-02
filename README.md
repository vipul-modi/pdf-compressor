# PDF Compressor CLI

A command-line tool to compress PDF files with configurable compression levels. Reduces file size by recompressing images and optimizing PDF streams.

## Features

- **Three compression levels** — low, medium, and high
- **Smart image recompression** — safely recompresses images while preserving transparency and small icons
- **Progress bar** — real-time page-by-page progress during compression
- **Size summary** — shows original size, compressed size, and reduction percentage
- **Safe defaults** — output goes next to the input file with `-compressed` appended

## Requirements

- Python 3.10+

## Quick Start

### macOS / Linux

```bash
chmod +x pdf-compressor.sh
./pdf-compressor.sh document.pdf
```

### Windows

```cmd
pdf-compressor.bat document.pdf
```

The launcher scripts automatically install dependencies on first run.

### Manual Installation

```bash
pip install -r requirements.txt
python compress.py document.pdf
```

## Usage

```
pdf-compressor [-h] [-o OUTPUT] [-l {low,medium,high}] input
```

### Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| `input` | Yes | Path to the input PDF file |
| `-o`, `--output` | No | Output file path. Defaults to `<input>-compressed.pdf` in the same folder |
| `-l`, `--level` | No | Compression level: `low`, `medium`, or `high`. Default: `medium` |

### Examples

```bash
# Compress with default medium level — output: report-compressed.pdf
python compress.py report.pdf

# High compression with custom output name
python compress.py report.pdf -o report-small.pdf -l high

# Low compression (faster, less size reduction)
python compress.py report.pdf -l low

# Compress a file from another folder — output saved next to input
python compress.py "C:\Users\me\Documents\large-report.pdf"
```

### Sample Output

```
  📄 report.pdf
     42 pages · medium compression

  📦 Compressing  ██████████████████████████████  42/42  100%  00:03
  💾 Saving       ██████████████████████████████  42/42  100%  00:01

  ┌──────────────────────────────────────────┐
  │     Compression Complete                 │
  ├──────────────────────────────────────────┤
  │   Original                      13.59 MB │
  │   Compressed                     4.92 MB │
  │   Reduction                        63.8% │
  └──────────────────────────────────────────┘

  Saved to: C:\Users\me\Documents\report-compressed.pdf
```

## Compression Levels

| Level | Image Quality | Stream Recompression | Best For |
|-------|--------------|---------------------|----------|
| **low** | 80% | No | Quick compression, minimal quality loss |
| **medium** | 50% | Yes | Balanced — good reduction with acceptable quality |
| **high** | 20% | Yes | Maximum reduction — may noticeably reduce image quality |

## How It Works

1. **Image recompression** — Scans each page for raster images and re-encodes them as optimized JPEGs at the selected quality level. Skips images with transparency masks, very small images, and unsupported color spaces. Only replaces an image if the compressed version is actually smaller.
2. **Resource cleanup** — Removes unreferenced objects and metadata bloat.
3. **Stream optimization** — Saves the PDF with compressed streams and object stream generation.

## License

MIT
