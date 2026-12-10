import json
import os
import subprocess
from pathlib import Path

from PIL import Image

# Pillow 9.0 (Ubuntu 22.04) exposes the same filter as Image.LANCZOS.
LANCZOS = getattr(Image, "Resampling", Image).LANCZOS

ROOT = Path(__file__).resolve().parents[1]
ENGINE = Path(os.environ.get('PDC_ENGINE', str(ROOT / 'bin' / 'image_filter')))
EXTENSIONS = {'.png', '.jpg', '.jpeg', '.bmp', '.ppm', '.pgm'}

def image_files(folder):
    return sorted(p for p in Path(folder).iterdir() if p.is_file() and p.suffix.lower() in EXTENSIONS)

def engine_args(source, filter_name, mode, threads=1, passes=1, output=None, *, blur_size=None):
    args = [str(ENGINE), '--input', str(source), '--filter', filter_name,
            '--mode', mode, '--threads', str(threads), '--passes', str(passes)]
    if blur_size is not None:
        args += ['--blur-size', str(blur_size)]
    if output is not None:
        args += ['--output', str(output)]
    return args

def run_engine(source, filter_name, mode, threads=1, passes=1, output=None, *, blur_size=None):
    result = subprocess.run(engine_args(source, filter_name, mode, threads, passes, output, blur_size=blur_size),
                            capture_output=True, text=True, check=False)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or 'Engine failed')
    return json.loads(result.stdout)
