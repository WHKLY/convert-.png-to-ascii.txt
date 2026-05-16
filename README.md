# PNG to Fastfetch ASCII

Convert PNG images into Fastfetch-compatible Braille ASCII logos.

This tool generates terminal-friendly ASCII art from PNG images and can add Fastfetch color prefixes like `$2`, `$3`, `$4`, etc.

## Features

- Convert PNG to Braille ASCII art
- Support transparent PNG images
- Generate Fastfetch-compatible `ascii.txt`
- Add optional color gradient prefixes
- Preview output in terminal

## Installation
Before get started, make sure you have python on your computer.

```bash
pip install pillow
```

## Usage
Before run the script, I recommend you to put the python script and the logo picture  in  `C:/Users/%YOURUSERNAME%/.config/fastfetch/`, and you should rename the picture as `logo.png`.
Then change to the directory and run the script:

```bash
cd C:\Users\%%YOURUSERNAME\.config\fastfetch\
```
```bash
python png_to_fastfetch_ascii.py logo.png \
  -o ascii.txt \
  --height 18 \
  --mode auto \
  --colors 2,3,4,5,6,7,8,9 \
  --preview
```

## Notes

Transparent PNGs and simple icons work best.

If the output looks inverted, try changing `--mode`:

```bash
--mode dark
--mode light
--mode auto
```

## License

MIT
