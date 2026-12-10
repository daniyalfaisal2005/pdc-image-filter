"""Independent pixel oracle plus CLI failures and exact OpenMP equivalence."""
import json
import random
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'scripts'))
from common import ENGINE, run_engine
from prepare_dataset import prepare
import zipfile

def oracle(image, name, blur_size=7):
    w, h = image.size
    source = image.load(); result = image.copy(); target = result.load()
    kernels = {'sharpen': [0,-2,0,-2,9,-2,0,-2,0],
               'edge': [-1,-1,-1,-1,8,-1,-1,-1,-1]}
    radius = blur_size // 2 if name == 'blur' else 1
    for y in range(radius, h-radius):
        for x in range(radius, w-radius):
            pixel = []
            for c in range(3):
                if name == 'blur':
                    value = sum(source[nx, ny][c]
                                for ny in range(y-radius, y+radius+1)
                                for nx in range(x-radius, x+radius+1)) // (blur_size**2)
                    pixel.append(value)
                    continue
                value = sum(kernels[name][(dy+1)*3+dx+1] * source[x+dx, y+dy][c]
                            for dy in (-1,0,1) for dx in (-1,0,1))
                if name == 'edge': value = abs(value)
                pixel.append(max(0, min(255, value)))
            target[x, y] = tuple(pixel)
    return result.tobytes()

class EngineTests(unittest.TestCase):
    def test_filters_against_oracle(self):
        rng = random.Random(629)
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for w, h in [(1,1), (2,4), (3,3), (5,5), (11,7), (64,37)]:
                image = Image.new('RGB',(w,h))
                image.putdata([tuple(rng.randrange(256) for _ in range(3)) for _ in range(w*h)])
                source = folder / 'input with spaces.png'; image.save(source)
                for name, size in [('blur', None), ('blur', 3), ('blur', 5),
                                   ('blur', 7), ('blur', 9), ('sharpen', None), ('edge', None)]:
                    expected = oracle(image, name, size or 7)
                    for mode, threads in [('sequential',1),('parallel',1),('parallel',2),('parallel',4)]:
                        with self.subTest(size=(w,h),filter=name,blur_size=size,mode=mode,threads=threads):
                            output = folder / 'result.png'
                            result = run_engine(source,name,mode,threads,passes=3,output=output,blur_size=size)
                            self.assertEqual(result.get('blur_size'), (size or 7) if name == 'blur' else None)
                            with Image.open(output) as actual: self.assertEqual(actual.tobytes(),expected)
                            self.assertEqual(result['checksum'],sum(expected)*3)
                            self.assertEqual(result['actual_threads'],threads)
                            self.assertGreaterEqual(result['filter_seconds'],0)

    def test_grayscale_and_alpha(self):
        with tempfile.TemporaryDirectory() as tmp:
            for mode in ('L','RGBA'):
                image = Image.new(mode,(7,5),100 if mode=='L' else (10,70,240,0))
                source=Path(tmp)/'source.png'; output=Path(tmp)/'result.png'; image.save(source)
                run_engine(source,'sharpen','parallel',4,output=output)
                with Image.open(output) as actual: self.assertEqual(actual.tobytes(),oracle(image.convert('RGB'),'sharpen'))

    def test_invalid_arguments_and_files(self):
        for arguments in [[], ['--input'], ['--input','missing.png','--filter','blur','--mode','parallel','--blur-size','0'],
                          ['--input','missing','--filter','blur','--mode','parallel','--threads','3'],
                          ['--input','missing','--filter','blur','--mode','sequential','--passes','0'],
                          ['--input','missing','--filter','blur','--mode','sequential','--blur-size','4'],
                          ['--input','missing','--filter','edge','--mode','sequential','--blur-size','7']]:
            self.assertEqual(subprocess.run([str(ENGINE)]+arguments,capture_output=True).returncode,2)
        with tempfile.TemporaryDirectory() as tmp:
            source=Path(tmp)/'valid.png'; Image.new('RGB',(4,4)).save(source)
            with self.assertRaises(RuntimeError):
                run_engine(source,'blur','sequential',output=Path(tmp)/'missing'/'out.png')
            corrupt=Path(tmp)/'bad.png'; corrupt.write_bytes(b'not an image')
            with self.assertRaises(RuntimeError): run_engine(corrupt,'blur','sequential')

    def test_dataset_subset_and_dimensions(self):
        with tempfile.TemporaryDirectory() as tmp:
            folder=Path(tmp); image=folder/'image.png'
            Image.new('RGB',(2000,1000),'navy').save(image)
            archive=folder/'dataset.zip'
            with zipfile.ZipFile(archive,'w') as z:
                for n in range(801,821): z.write(image,f'DIV2K_valid_HR/{n:04d}.png')
                z.writestr('../../unwanted.txt','must not extract')
            prepare(archive,folder/'data')
            self.assertEqual(len(list((folder/'data'/'prepared').glob('*.png'))),20)
            with Image.open(folder/'data'/'prepared'/'0801.png') as im: self.assertEqual(im.size,(1920,960))
            self.assertTrue((folder/'data'/'manifest.csv').exists())
            self.assertFalse((folder/'unwanted.txt').exists())

if __name__ == '__main__':
    unittest.main(verbosity=2)
