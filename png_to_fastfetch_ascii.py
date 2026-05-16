#!/usr/bin/env python3
"""Convert a PNG/JPG/WebP image into a Fastfetch-friendly Braille ASCII logo.

Output format uses Fastfetch color placeholders like $2 at the beginning of
lines, matching configs with logo.color { "2": "#..." }.
"""
from __future__ import annotations

import argparse
from pathlib import Path
from typing import Iterable, List, Tuple

from PIL import Image, ImageChops

BRAILLE_DOTS = {
    (0, 0): 0x01,
    (0, 1): 0x02,
    (0, 2): 0x04,
    (0, 3): 0x40,
    (1, 0): 0x08,
    (1, 1): 0x10,
    (1, 2): 0x20,
    (1, 3): 0x80,
}


def parse_colors(text: str) -> List[str]:
    colors = [x.strip().lstrip('$') for x in text.split(',') if x.strip()]
    if not colors:
        raise ValueError('At least one color number is required')
    for color in colors:
        if not color.isdigit():
            raise ValueError(f'Color must be a Fastfetch numeric placeholder, got {color!r}')
    return colors


def trim_transparent(img: Image.Image) -> Image.Image:
    if img.mode != 'RGBA':
        return img
    alpha = img.getchannel('A')
    bbox = alpha.getbbox()
    return img.crop(bbox) if bbox else img


def resize_for_braille(img: Image.Image, char_height: int | None, char_width: int | None) -> Image.Image:
    """Resize image so output is char_height rows or char_width columns.

    One Braille character represents 2 horizontal x 4 vertical pixels. Terminal
    cells are taller than wide visually, so this mapping usually looks natural.
    """
    w, h = img.size
    if char_height is not None:
        target_px_h = max(4, char_height * 4)
        target_px_w = max(2, round(w * target_px_h / h))
    elif char_width is not None:
        target_px_w = max(2, char_width * 2)
        target_px_h = max(4, round(h * target_px_w / w))
    else:
        target_px_h = max(4, 18 * 4)
        target_px_w = max(2, round(w * target_px_h / h))

    # Pad to Braille block size.
    target_px_w += target_px_w % 2
    target_px_h += (-target_px_h) % 4
    return img.resize((target_px_w, target_px_h), Image.Resampling.LANCZOS)


def has_useful_alpha(img: Image.Image) -> bool:
    if img.mode != 'RGBA':
        return False
    alpha = img.getchannel('A')
    extrema = alpha.getextrema()
    return extrema[0] < 250 # type: ignore


def make_mask(img: Image.Image, mode: str, threshold: int, alpha_threshold: int) -> Image.Image:
    rgba = img.convert('RGBA')
    alpha = rgba.getchannel('A')
    gray = rgba.convert('L')

    if mode == 'auto':
        mode = 'alpha' if has_useful_alpha(rgba) else 'dark'

    if mode == 'alpha':
        return alpha.point(lambda a: 255 if a > alpha_threshold else 0, mode='1') # type: ignore
    if mode == 'dark':
        visible = alpha.point(lambda a: 255 if a > alpha_threshold else 0) # type: ignore
        dark = gray.point(lambda g: 255 if g < threshold else 0) # type: ignore
        return ImageChops.multiply(visible, dark).convert('1')
    if mode == 'light':
        visible = alpha.point(lambda a: 255 if a > alpha_threshold else 0) # type: ignore
        light = gray.point(lambda g: 255 if g > threshold else 0) # type: ignore
        return ImageChops.multiply(visible, light).convert('1')
    raise ValueError(f'Unknown mode: {mode}')


def mask_to_braille_lines(mask: Image.Image) -> List[str]:
    w, h = mask.size
    px = mask.load()
    lines: List[str] = []
    for y in range(0, h, 4):
        chars: List[str] = []
        for x in range(0, w, 2):
            code = 0x2800
            for dy in range(4):
                for dx in range(2):
                    if x + dx < w and y + dy < h and px[x + dx, y + dy]: # type: ignore
                        code += BRAILLE_DOTS[(dx, dy)]
            chars.append(chr(code))
        # Strip blank Braille cells on the right, but preserve intentional left spacing.
        lines.append(''.join(chars).rstrip(chr(0x2800)))
    return lines


def add_line_colors(lines: Iterable[str], colors: List[str]) -> List[str]:
    lines = list(lines)
    if not lines:
        return []
    if len(colors) == 1:
        return [f'${colors[0]}{line}' for line in lines]

    out: List[str] = []
    n = len(lines)
    for i, line in enumerate(lines):
        idx = round(i * (len(colors) - 1) / max(1, n - 1))
        out.append(f'${colors[idx]}{line}')
    return out


def main() -> None:
    parser = argparse.ArgumentParser(description='Convert an image to Fastfetch Braille ASCII logo text.')
    parser.add_argument('input', help='Input image path, for example logo.png')
    parser.add_argument('-o', '--output', default='ascii.txt', help='Output txt path')
    parser.add_argument('--height', type=int, default=18, help='Output height in terminal text rows')
    parser.add_argument('--width', type=int, default=None, help='Output width in terminal text columns; overrides --height if set')
    parser.add_argument('--mode', choices=['auto', 'alpha', 'dark', 'light'], default='auto', help='How pixels become dots')
    parser.add_argument('--threshold', type=int, default=160, help='Luminance threshold for dark/light modes, 0-255')
    parser.add_argument('--alpha-threshold', type=int, default=20, help='Alpha threshold for transparent images, 0-255')
    parser.add_argument('--colors', default='2,3,4,5,6,7,8,9', help='Fastfetch color numbers as vertical gradient, e.g. 2,3,4,5')
    parser.add_argument('--no-trim', action='store_true', help='Do not trim transparent borders')
    parser.add_argument('--preview', action='store_true', help='Print output to console')
    args = parser.parse_args()

    colors = parse_colors(args.colors)
    img = Image.open(args.input).convert('RGBA')
    if not args.no_trim:
        img = trim_transparent(img)
    img = resize_for_braille(img, None if args.width else args.height, args.width)
    mask = make_mask(img, args.mode, args.threshold, args.alpha_threshold)
    lines = add_line_colors(mask_to_braille_lines(mask), colors)

    output = Path(args.output)
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text('\n'.join(lines) + '\n', encoding='utf-8')

    if args.preview:
        print('\n'.join(lines))
    print(f'Wrote {output} ({len(lines)} lines)')


if __name__ == '__main__':
    main()
