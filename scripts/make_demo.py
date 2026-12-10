"""Create three small, original synthetic fixtures for an offline GUI demo."""
from pathlib import Path
from PIL import Image, ImageDraw

def main():
    folder = Path(__file__).resolve().parents[1] / 'data' / 'demo'
    folder.mkdir(parents=True, exist_ok=True)
    w, h = 640, 360
    gradient = Image.new('RGB', (w, h))
    gradient.putdata([(x * 255 // (w - 1), y * 255 // (h - 1), (x + y) % 256)
                      for y in range(h) for x in range(w)])
    gradient.save(folder / 'gradient.png')
    shapes = Image.new('RGB', (w, h), 'white')
    draw = ImageDraw.Draw(shapes)
    draw.rectangle((35, 45, 265, 290), fill='navy')
    draw.ellipse((300, 40, 570, 310), fill='orange', outline='black', width=8)
    draw.line((0, 350, 630, 10), fill='crimson', width=9)
    shapes.save(folder / 'shapes.png')
    checker = Image.new('RGB', (w, h))
    checker.putdata([((240, 240, 240) if (x // 24 + y // 24) % 2 else (20, 60, 120))
                     for y in range(h) for x in range(w)])
    checker.save(folder / 'checker.png')
    print(f'Demo images: {folder}')

if __name__ == '__main__':
    main()
