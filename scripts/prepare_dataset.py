"""Download/extract the selected DIV2K subset and prepare reproducible RGB PNGs."""
import argparse
import csv
import hashlib
import shutil
import urllib.request
import zipfile
from pathlib import Path
from PIL import Image, ImageOps
from common import ROOT, LANCZOS

URL = 'https://data.vision.ee.ethz.ch/cvl/DIV2K/DIV2K_valid_HR.zip'

SCALING_SIZES = ((960, 540), (960, 1080), (1920, 1080))

def prepare(archive, destination, *, scaling=False):
    original = destination / 'original'
    outputs = [(destination / 'prepared', destination / 'manifest.csv', None)]
    if scaling:
        outputs = []
        for width, height in SCALING_SIZES:
            folder = destination / f'prepared-{width}x{height}'
            outputs.append((folder, folder / 'manifest.csv', (width, height)))
    original.mkdir(parents=True, exist_ok=True)
    for folder, _, _ in outputs:
        folder.mkdir(parents=True, exist_ok=True)
    rows = {folder: [] for folder, _, _ in outputs}
    with zipfile.ZipFile(archive) as z:
        for number in range(801, 821):
            name = f'{number:04d}.png'
            matches = [i for i in z.infolist() if Path(i.filename).name == name]
            if len(matches) != 1:
                raise ValueError(f'Expected exactly one {name} in archive')
            # Only copy a selected basename; do not extract arbitrary archive paths.
            with z.open(matches[0]) as source, (original / name).open('wb') as target:
                shutil.copyfileobj(source, target)
            with Image.open(original / name) as im:
                original_size = im.size
                rgb = ImageOps.exif_transpose(im).convert('RGB')
                for folder, _, dimensions in outputs:
                    if dimensions is None:
                        rgb.thumbnail((1920, 1080), LANCZOS)
                        image = rgb
                    else:
                        image = ImageOps.fit(rgb, dimensions, LANCZOS,
                                             centering=(0.5, 0.5))
                    path = folder / name
                    image.save(path)
                    width, height = image.size
                    digest = hashlib.sha256(path.read_bytes()).hexdigest()
                    rows[folder].append(dict(file=name, original_width=original_size[0],
                                             original_height=original_size[1], width=width,
                                             height=height, pixels=width * height, sha256=digest))
                    print(f'{folder.name}/{name}: {width} x {height}', flush=True)
    for folder, manifest, _ in outputs:
        records = rows[folder]
        with manifest.open('w', newline='') as f:
            writer = csv.DictWriter(f, fieldnames=list(records[0]))
            writer.writeheader()
            writer.writerows(records)
        print(f'Prepared {len(records)} images in {folder}: '
              f'{sum(row["pixels"] for row in records):,} pixels per pass.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--archive', type=Path, help='Use an already downloaded validation ZIP')
    parser.add_argument('--destination', type=Path, default=ROOT / 'data')
    parser.add_argument('--scaling', action='store_true',
                        help='Prepare exact-size, center-cropped datasets for strong and weak scaling')
    args = parser.parse_args()
    args.destination.mkdir(parents=True, exist_ok=True)
    archive = args.archive or args.destination / 'DIV2K_valid_HR.zip'
    if not archive.exists():
        if args.archive:
            parser.error('The supplied archive does not exist')
        print('Downloading the full validation archive; only 20 images will be extracted.', flush=True)
        temporary = archive.with_suffix('.part')
        try:
            with urllib.request.urlopen(URL, timeout=60) as source, temporary.open('wb') as target:
                shutil.copyfileobj(source, target, length=1024 * 1024)
            temporary.replace(archive)
        except Exception:
            temporary.unlink(missing_ok=True)
            raise
    prepare(archive, args.destination, scaling=args.scaling)

if __name__ == '__main__':
    main()
