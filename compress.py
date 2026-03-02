#!/usr/bin/env python3
"""PDF Compressor CLI — compress PDF files with configurable compression levels."""

import argparse
import os
import sys
from pathlib import Path

import pikepdf
from tqdm import tqdm


COMPRESSION_SETTINGS = {
    "low": {
        "compress_streams": True,
        "object_stream_mode": pikepdf.ObjectStreamMode.generate,
        "recompress_flate": False,
        "image_quality": 80,
    },
    "medium": {
        "compress_streams": True,
        "object_stream_mode": pikepdf.ObjectStreamMode.generate,
        "recompress_flate": True,
        "image_quality": 50,
    },
    "high": {
        "compress_streams": True,
        "object_stream_mode": pikepdf.ObjectStreamMode.generate,
        "recompress_flate": True,
        "image_quality": 20,
    },
}


def build_output_path(input_path: str, output_arg: str | None) -> str:
    """Determine the output file path. Defaults to same folder as input."""
    if output_arg:
        return str(Path(output_arg).resolve())

    p = Path(input_path).resolve()
    return str(p.parent / f"{p.stem}-compressed{p.suffix}")




def compress_pdf(input_path: str, output_path: str, level: str) -> tuple[int, int]:
    """
    Compress a PDF file and return (original_size, compressed_size) in bytes.
    """
    settings = COMPRESSION_SETTINGS[level]
    original_size = os.path.getsize(input_path)

    pdf = pikepdf.open(input_path)
    total_pages = len(pdf.pages)

    print(f"\n  📄 {Path(input_path).name}")
    print(f"     {total_pages} pages · {level} compression\n")

    BAR_FMT = "  {desc}  {bar:30}  {n_fmt}/{total_fmt}  {percentage:3.0f}%  {elapsed}"

    # Step 1: Image recompression (page-by-page progress)
    with tqdm(total=total_pages, desc="📦 Compressing", bar_format=BAR_FMT) as pbar:
        for page in pdf.pages:
            resources = page.get("/Resources")
            if resources is not None:
                xobjects = resources.get("/XObject")
                if xobjects is not None:
                    for key in list(xobjects.keys()):
                        obj = xobjects[key]
                        if not isinstance(obj, pikepdf.Stream):
                            continue
                        if obj.get("/Subtype") != "/Image":
                            continue

                        # Skip images with masks or soft masks (transparency)
                        if obj.get("/SMask") or obj.get("/Mask"):
                            continue

                        # Skip very small images (icons, bullets)
                        width = int(obj.get("/Width", 0))
                        height = int(obj.get("/Height", 0))
                        if width < 32 or height < 32:
                            continue

                        try:
                            pim = pikepdf.PdfImage(obj)
                            pil_image = pim.as_pil_image()

                            # Only recompress RGB/grayscale images
                            if pil_image.mode not in ("RGB", "L", "RGBA", "P", "LA"):
                                continue

                            from io import BytesIO

                            if pil_image.mode in ("RGBA", "P", "LA"):
                                pil_image = pil_image.convert("RGB")

                            buf = BytesIO()
                            pil_image.save(
                                buf,
                                format="JPEG",
                                quality=settings["image_quality"],
                                optimize=True,
                            )
                            buf.seek(0)
                            raw = buf.read()

                            # Only replace if we actually reduced size
                            original_data = obj.read_raw_bytes()
                            if len(raw) < len(original_data):
                                obj.write(raw, filter=pikepdf.Name("/DCTDecode"))
                                if pil_image.mode == "L":
                                    obj["/ColorSpace"] = pikepdf.Name("/DeviceGray")
                                else:
                                    obj["/ColorSpace"] = pikepdf.Name("/DeviceRGB")
                                obj["/Width"] = width
                                obj["/Height"] = height
                                obj["/BitsPerComponent"] = 8
                        except Exception:
                            continue
            pbar.update(1)

    # Step 2: Remove unreferenced objects and metadata bloat
    pdf.remove_unreferenced_resources()

    # Step 3: Save with stream-level compression settings
    with tqdm(total=total_pages, desc="💾 Saving     ", bar_format=BAR_FMT) as pbar:
        pdf.save(
            output_path,
            compress_streams=settings["compress_streams"],
            object_stream_mode=settings["object_stream_mode"],
            recompress_flate=settings["recompress_flate"],
        )
        pbar.update(total_pages)

    pdf.close()
    compressed_size = os.path.getsize(output_path)
    return original_size, compressed_size


def format_size(size_bytes: int) -> str:
    """Format byte count to a human-readable string."""
    for unit in ("B", "KB", "MB", "GB"):
        if size_bytes < 1024:
            return f"{size_bytes:.2f} {unit}"
        size_bytes /= 1024
    return f"{size_bytes:.2f} TB"


def print_summary(original: int, compressed: int, output_path: str) -> None:
    """Print compression results."""
    if original > 0:
        reduction = (1 - compressed / original) * 100
    else:
        reduction = 0.0

    W = 40  # inner width between │ and │
    reduction_str = f"{reduction:.1f}%"
    orig_str = format_size(original)
    comp_str = format_size(compressed)
    filename = Path(output_path).name

    def row(text: str) -> str:
        return f"  │ {text:<{W}} │"

    print()
    print(f"  ┌{'─' * (W + 2)}┐")
    print(row("    Compression Complete"))
    print(f"  ├{'─' * (W + 2)}┤")
    print(row(f"  Original    {orig_str:>{W - 14}}"))
    print(row(f"  Compressed  {comp_str:>{W - 14}}"))
    print(row(f"  Reduction   {reduction_str:>{W - 14}}"))
    print(f"  └{'─' * (W + 2)}┘")
    print(f"\n  Saved to: {Path(output_path).resolve()}")
    print()


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog="pdf-compressor",
        description="Compress PDF files with configurable compression levels.",
    )
    parser.add_argument("input", help="Path to the input PDF file")
    parser.add_argument(
        "-o", "--output",
        help="Output file name (default: <input>-compressed.pdf)",
        default=None,
    )
    parser.add_argument(
        "-l", "--level",
        help="Compression level (default: medium)",
        choices=["low", "medium", "high"],
        default="medium",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)

    input_path = args.input
    if not os.path.isfile(input_path):
        print(f"Error: file not found: {input_path}", file=sys.stderr)
        return 1

    if not input_path.lower().endswith(".pdf"):
        print("Error: input file must be a PDF (.pdf)", file=sys.stderr)
        return 1

    output_path = build_output_path(input_path, args.output)

    try:
        original, compressed = compress_pdf(input_path, output_path, args.level)
    except pikepdf.PdfError as exc:
        print(f"Error processing PDF: {exc}", file=sys.stderr)
        return 1
    except Exception as exc:
        print(f"Unexpected error: {exc}", file=sys.stderr)
        return 1

    print_summary(original, compressed, output_path)
    return 0


if __name__ == "__main__":
    sys.exit(main())
