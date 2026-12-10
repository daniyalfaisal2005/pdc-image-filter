"""Filtering-only batch measurements: sequential and 1/2/4-thread OpenMP."""
import argparse
import csv
import datetime
import json
import platform
import random
import resource
import subprocess
import time
from pathlib import Path
from common import ROOT, image_files, run_engine

def positive(value):
    n = int(value)
    if n < 1:
        raise argparse.ArgumentTypeError('Must be positive')
    return n

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--experiment', choices=('main', 'strong', 'weak'), default='main')
    parser.add_argument('--input', type=Path,
                        help='Image folder for main/strong, or parent of the prepared size folders for weak')
    parser.add_argument('--trials', type=positive, default=5)
    parser.add_argument('--passes', type=positive, default=1)
    parser.add_argument('--output', type=Path, help='New experiment directory; must not already exist')
    args = parser.parse_args()
    data = ROOT / 'data'
    configs = [('parallel', 1), ('parallel', 2), ('parallel', 4)]
    dimensions = {'strong': [(1920, 1080)] * 3,
                  'weak': [(960, 540), (960, 1080), (1920, 1080)]}
    if args.experiment == 'main':
        configs.insert(0, ('sequential', 1))
        folders = [args.input or data / 'prepared'] * len(configs)
        expected_sizes = [None] * len(configs)
    else:
        expected_sizes = dimensions[args.experiment]
        if args.experiment == 'strong':
            folders = [args.input or data / 'prepared-1920x1080'] * len(configs)
        else:
            folders = [(args.input or data) / f'prepared-{w}x{h}' for w, h in expected_sizes]
    workloads = {}
    for config, folder, size in zip(configs, folders, expected_sizes):
        if not folder.is_dir():
            parser.error(f'{folder} is missing. Prepare data first.')
        workloads[config] = image_files(folder), size
    ids = [f'{n:04d}.png' for n in range(801, 821)]
    for files, expected_size in workloads.values():
        if not files:
            parser.error('No supported input images; prepare data first.')
        if expected_size and [p.name for p in files] != ids:
            parser.error(f'{files[0].parent} must contain exactly DIV2K images 0801.png–0820.png')
    destination = args.output or ROOT / 'results' / datetime.datetime.now().strftime(
        f'{args.experiment}-%Y%m%d-%H%M%S-%f')
    destination.mkdir(parents=True, exist_ok=False)
    metadata = dict(platform=platform.platform(), processor=platform.processor(),
                    experiment=args.experiment, passes=args.passes, trials=args.trials, blur_size=7,
                    workloads=[dict(mode=mode, threads=threads, input=str(files[0].parent.resolve()),
                                    files=[p.name for p in files], expected_size=size)
                               for (mode, threads), (files, size) in workloads.items()],
                    timing='Sum of per-image filtering intervals; excludes IO and checksums')
    for command, key in [(['gcc', '--version'], 'compiler'), (['lscpu'], 'cpu'), (['free', '-h'], 'memory')]:
        try:
            metadata[key] = subprocess.check_output(command, text=True)
        except (OSError, subprocess.CalledProcessError):
            metadata[key] = 'Unavailable'
    (destination / 'environment.json').write_text(json.dumps(metadata, indent=2))
    fields = ['experiment', 'filter', 'mode', 'requested_threads', 'actual_threads', 'trial', 'image_count',
              'pixels_per_pass', 'passes', 'total_pixel_operations', 'filter_seconds',
              'batch_wall_seconds', 'engine_cpu_percent', 'blur_size']
    with (destination / 'raw.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=fields); writer.writeheader()
        for filter_name in ('blur', 'sharpen', 'edge'):
            # Warm-up trial is a full batch for every configuration and is not recorded.
            checksums = {}
            blur_size = 7 if filter_name == 'blur' else None
            for (mode, threads), (files, expected_size) in workloads.items():
                for source in files:
                    result = run_engine(source, filter_name, mode, threads, args.passes,
                                        blur_size=blur_size)
                    if result['actual_threads'] != threads:
                        raise RuntimeError(f'Warm-up requested {threads} threads but observed '
                                           f'{result["actual_threads"]}')
                    size = result['width'], result['height']
                    if expected_size and size != expected_size:
                        raise RuntimeError(f'{source}: expected {expected_size}, found {size}')
                    previous = checksums.setdefault(source, result['checksum'])
                    if previous != result['checksum']:
                        raise RuntimeError(f'{source}: checksum mismatch across configurations')
            for trial in range(1, args.trials + 1):
                order = configs.copy(); random.Random(trial).shuffle(order)
                for mode, threads in order:
                    files, _ = workloads[mode, threads]
                    seconds = pixels = 0
                    actual_counts = set()
                    cpu_start = resource.getrusage(resource.RUSAGE_CHILDREN)
                    wall_start = time.perf_counter()
                    for source in files:
                        result = run_engine(source, filter_name, mode, threads, args.passes,
                                            blur_size=blur_size)
                        if result['checksum'] != checksums[source]:
                            raise RuntimeError(f'{source}: checksum changed after warm-up')
                        seconds += result['filter_seconds']
                        pixels += result['width'] * result['height']
                        actual_counts.add(result['actual_threads'])
                    wall_seconds = time.perf_counter() - wall_start
                    cpu_end = resource.getrusage(resource.RUSAGE_CHILDREN)
                    cpu_seconds = ((cpu_end.ru_utime - cpu_start.ru_utime) +
                                   (cpu_end.ru_stime - cpu_start.ru_stime))
                    if actual_counts != {threads}:
                        raise RuntimeError(f'Requested {threads} threads but observed {actual_counts}; results incomplete')
                    row = dict(experiment=args.experiment, filter=filter_name, mode=mode,
                               requested_threads=threads, actual_threads=threads,
                               trial=trial, image_count=len(files), pixels_per_pass=pixels, passes=args.passes,
                               total_pixel_operations=pixels * args.passes, filter_seconds=seconds,
                               batch_wall_seconds=wall_seconds,
                               engine_cpu_percent=100 * cpu_seconds / wall_seconds, blur_size=blur_size)
                    writer.writerow(row); f.flush()
                    print(f'{filter_name:7} {mode:10} threads={threads} trial={trial}: {seconds:.6f}s', flush=True)
    print(f'Results: {destination}\nCreate graphs: python3 scripts/plot_results.py "{destination / "raw.csv"}"')

if __name__ == '__main__':
    main()
