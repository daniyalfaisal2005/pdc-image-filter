"""Create Excel-readable summaries and PNG performance charts from real trials."""
import argparse
import csv
import math
import statistics
from collections import defaultdict
from pathlib import Path
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

CONFIGS = (('sequential', 1), ('parallel', 1), ('parallel', 2), ('parallel', 4))

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('csv', type=Path)
    args = parser.parse_args()
    groups = defaultdict(list)
    experiments = set()
    with args.csv.open(newline='') as f:
        for row in csv.DictReader(f):
            experiments.add(row.get('experiment', 'main'))
            key = (row['filter'], row['mode'], int(row['actual_threads']))
            seconds = float(row['filter_seconds'])
            if not math.isfinite(seconds) or seconds <= 0:
                parser.error(f'{key} requires a finite, positive filtering time')
            groups[key].append(seconds)
    filters = sorted({name for name, _, _ in groups})
    if not filters:
        parser.error('No benchmark trials found')
    if len(experiments) != 1 or not experiments <= {'main', 'strong', 'weak'}:
        parser.error('Expected trials from one main, strong or weak experiment')
    experiment = experiments.pop()
    configs = CONFIGS if experiment == 'main' else CONFIGS[1:]
    baseline_mode = configs[0][0]
    for name in filters:
        counts = [len(groups[name, mode, threads]) for mode, threads in configs]
        if not counts[0] or len(set(counts)) != 1:
            parser.error(f'{name} needs the same number of trials for every {experiment} configuration')

    summary = []
    for name in filters:
        baseline = statistics.mean(groups[name, baseline_mode, 1])
        rows = []
        for mode, threads in configs:
            values = groups[name, mode, threads]
            mean = statistics.mean(values)
            speedup = baseline / mean
            rows.append(dict(experiment=experiment, filter=name, mode=mode, threads=threads, mean_seconds=mean,
                             sample_stdev_seconds=statistics.stdev(values) if len(values) > 1 else None,
                             median_seconds=statistics.median(values), speedup=speedup,
                             efficiency_percent=100 * speedup if experiment == 'weak' else 100 * speedup / threads, trials=len(values)))
        summary.extend(rows)

        fig, axes = plt.subplots(1, 3, figsize=(13, 4))
        parallel = [row for row in rows if row['mode'] == 'parallel']
        threads = [row['threads'] for row in parallel]
        for axis, field, label in zip(axes, ('mean_seconds', 'speedup', 'efficiency_percent'),
                                      ('Mean filtering time (s)', 'Weak scaling ratio' if experiment == 'weak' else 'Speedup',
                                       'Efficiency (%)')):
            values = [row[field] for row in parallel]
            if field == 'mean_seconds' and parallel[0]['trials'] > 1:
                deviations = [row['sample_stdev_seconds'] for row in parallel]
                axis.errorbar(threads, values, yerr=deviations, marker='o', capsize=4,
                              label='OpenMP mean ± sample SD')
            else:
                axis.plot(threads, values, marker='o')
            axis.set(xlabel='OpenMP threads', ylabel=label, xticks=threads)
            axis.grid(alpha=.25)
        axes[0].axhline(baseline, color='gray', linestyle='--', label=f'{baseline_mode.capitalize()}-1 mean')
        axes[0].legend()
        fig.suptitle(f'{name.title()} — {experiment} experiment')
        fig.tight_layout()
        fig.savefig(args.csv.parent / f'{name}_performance.png', dpi=160)
        plt.close(fig)
    with (args.csv.parent / 'summary.csv').open('w', newline='') as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    print(f'Saved summary.csv and {len(filters)} performance chart(s) in {args.csv.parent}')

if __name__ == '__main__':
    main()
