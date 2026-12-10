# PDC Image Filter: Parallel Image Filtering Using OpenMP

A runnable Ubuntu project for PDC, Section E: a C/OpenMP image engine, Python/Tkinter GUI, DIV2K preparation, correctness tests and reproducible performance experiments.

Project group: Daniyal Faisal (23K-0629) and Muhammad Rafay Khan (23K-0689).

The final project report, including methodology, measured results, scaling analysis, limitations and conclusion, is available in [`docs/Parallel Image Filtering Using OpenMP - Final Report.pdf`](docs/Parallel%20Image%20Filtering%20Using%20OpenMP%20-%20Final%20Report.pdf). The original framing and objectives are in the revised proposal supplied with the project.

## Reproduce from GitHub

The repository includes the selected DIV2K validation images, prepared datasets for the main and scaling experiments, benchmark CSVs/charts, and the original DIV2K validation archive. The archive is stored with Git LFS because it exceeds GitHub's regular Git file-size limit. Install Git LFS before cloning so the archive is checked out correctly:

```bash
sudo apt-get update
sudo apt-get install git-lfs
git lfs install
git clone https://github.com/daniyalfaisal2005/pdc-image-filter.git
cd pdc-image-filter
```

The archive is not needed to run the application or reproduce the included benchmark analysis: the prepared image folders are already included. To regenerate them, follow **Get the approved dataset** below. A GitHub-generated source ZIP does not perform a Git LFS checkout; use `git clone` with Git LFS installed to retrieve the archive.

## Start on Ubuntu

From the cloned project directory, run:

```bash
bash setup_ubuntu.sh
bash run_gui.sh
```

The setup script installs packages through Ubuntu's package manager, compiles the C engine, generates three offline demo images and runs correctness tests. It needs Internet access and sudo for dependency installation. No pip/virtual environment is required. Use Python 3.10 or newer. The resize code supports the Pillow 9.0 packages provided by Ubuntu 22.04.

In the GUI, select `data/demo`, choose a filter and mode, and press **Run filter**. Outputs and `timings.csv` go into a new timestamped subfolder of `outputs/`. Repeated runs do not overwrite previous results.

Run from Ubuntu's graphical desktop, not a terminal-only Ubuntu Server session. Copy the project into your Linux home directory rather than building on a Windows shared folder. Docker is only a developer test tool; you do not need it to run this project.

## Get the approved dataset

```bash
python3 scripts/prepare_dataset.py
```

This uses the bundled official DIV2K validation archive (all 100 validation images) to extract **only 0801.png–0820.png** and create RGB images under `data/prepared`. The source archive is also available from the official DIV2K site linked below. Internet access is needed only if you download it again or clone without LFS data.

If you have already downloaded the archive:

```bash
python3 scripts/prepare_dataset.py --archive "$HOME/Downloads/DIV2K_valid_HR.zip"
```

Preparation preserves aspect ratio, uses Lanczos resizing, and fits each image within 1920 × 1080 without upscaling smaller inputs. Original files remain in `data/original`. `data/manifest.csv` records dimensions, pixel counts and SHA-256 hashes. Select `data/prepared` in the GUI for the approved workload. The GUI itself processes selected files at their actual dimensions; it does not silently resize them.

For scaling runs, generate all three exact-size datasets from the same archive:

```bash
python3 scripts/prepare_dataset.py --scaling
```

This creates `data/prepared-960x540`, `data/prepared-960x1080` and `data/prepared-1920x1080`, each with its own manifest. Each image is proportionally resized and center-cropped using Lanczos resampling. Use the 1920 × 1080 set for strong scaling and the three sizes in order for weak scaling at 1, 2 and 4 threads. Pass `--archive` if the ZIP is elsewhere.

Official dataset: <https://data.vision.ee.ethz.ch/cvl/DIV2K/>. It is provided for academic research, with copyright retained by original image owners. Cite the dataset and challenge papers listed in `docs/REPORT_TEMPLATE.md`.

## Engine commands

```bash
make
./bin/image_filter --input data/demo/shapes.png --output outputs.png \
  --filter blur --mode sequential

./bin/image_filter --input data/demo/shapes.png --output edges.png \
  --filter edge --mode parallel --threads 4

# No output file: compute and report timing/checksum only.
./bin/image_filter --input data/demo/shapes.png \
  --filter sharpen --mode parallel --threads 2 --passes 10
```

- Filters: `blur`, `sharpen`, `edge`.
- Modes: `sequential`, `parallel`.
- Supported OpenMP thread requests: 1, 2 or 4. Sequential mode always runs the serial path and reports one thread.
- `--passes` repeats the filter against the unchanged input. Valid range: 1–100000; use sensible values on the laptop.
- Output files are PNG regardless of the filename extension; use `.png`.
- Input: PNG, JPEG, BMP, PPM or PGM. Input is converted to three-channel RGB; alpha is discarded, not composited.
- A 40-million-pixel input cap prevents inadvertently processing enormous images. Prepare the dataset first.
- Blur uses an equally weighted box kernel. Use `--blur-size 3|5|7|9` with `--filter blur` to choose its width and height. The default is 7 × 7, as specified in the proposal. Sharpening and edge detection use 3 × 3 kernels. Pixels without a complete neighbourhood are copied unchanged.
- Success writes one JSON record to stdout. Diagnostics go to stderr. Nonzero exit codes indicate failure.

## GUI behaviour

- Supports individual images and non-recursive folders of high-resolution images, processing one image at a time on a single multicore node.
- Offers filter, sequential/parallel mode, thread count, original/result previews and output-folder selection.
- Selecting Blur reveals a size dropdown with 3 × 3, 5 × 5, 7 × 7 and 9 × 9. The output filename and timings CSV record the selected size.
- With one image selected, each press of **Run filter** measures the chosen mode and thread count. The timings table keeps the latest time for each mode/thread setting. Run Sequential on the same image and filter settings to establish the speedup baseline.
- Choose **Benchmark** with one image selected to run the selected filter, mode and thread count and save the comparison table as `benchmark.xlsx` in a new benchmark folder under **Save in**. Each workbook uses the latest timing per configuration for that image and filter setting.
- Processes one image at a time. Only current previews are retained.
- Uses a background worker for subprocess management; Tk widgets are updated only by the main event loop.
- Cancel terminates the current engine process; completed outputs remain. An interrupted output file may be incomplete and should not be used.
- A failed batch image stops that batch and shows the error; earlier completed images and timing rows remain saved.
- The displayed time is the sum of **filtering time**, not loading/saving/GUI waiting time.

## Correctness tests

```bash
make test
```

The tests use an independent Python pixel oracle for all kernels, compare the sequential and 1/2/4-thread implementations, verify repeated-pass checksums, test tiny/odd/non-square images and grayscale/alpha conversion, exercise invalid inputs and output failures, and validate dataset subset selection/resizing using a synthetic ZIP.

The GUI integration smoke test requires a display. Run it with:

```bash
python3 scripts/make_demo.py
python3 tests/gui_smoke.py
```

For a headless test, install `xvfb xauth` and use `xvfb-run -a python3 tests/gui_smoke.py`.

## Benchmark the project on your VM

The repository also includes the benchmark evidence used by the final report under `results/`: raw trial CSVs, environment records, summaries and charts for the main, strong-scaling and weak-scaling experiments. The report identifies the measured KVM environment and explains how these results compare with the originally proposed VirtualBox setup. Use the commands below to run fresh experiments on your own machine; keep new results separate from the recorded runs.

Close unnecessary host applications and use consistent VM settings. Start with a pilot:

```bash
python3 scripts/benchmark.py --input data/prepared --trials 1 --passes 1
```

Inspect the batch filtering times. If they are too short to demonstrate substantial computation, use a larger **fixed** pass count across all configurations. More passes increase time, not the number of unique images or concurrent image buffers. Do not assume the initial 20-image workload automatically satisfies the course's large-problem requirement.

Run the official experiment (replace 1 with your calibrated pass count):

```bash
python3 scripts/benchmark.py --input data/prepared --trials 5 --passes 1
```

For each filter there is an unrecorded full-batch warm-up per configuration, then five measured trials for sequential, OpenMP-1, OpenMP-2 and OpenMP-4. Configuration order rotates deterministically across trials. One experiment produces 60 measured CSV rows. Fresh subprocesses are used per image; team startup remains included in filtering time. Warm-ups warm system/input caches but are not a promise of a persistent OpenMP team.

The program prints the experiment folder and plotting command:

```bash
python3 scripts/plot_results.py results/benchmark-REPLACE_WITH_ACTUAL_FOLDER/raw.csv
```

Results:

- `raw.csv`: measured batch filtering times and engine CPU utilization. CPU utilization covers the full engine subprocess lifetime and is reported relative to one CPU, independent of the filtering-only timings.
- `environment.json`: Linux/CPU/compiler details, selected files and workload settings.
- `summary.csv`: mean and median times, sample standard deviation, speedup and efficiency. The standard deviation is blank for single-trial pilots.
- `blur_performance.png`, `sharpen_performance.png`, `edge_performance.png`: three charts per filter.

The time plots show mean OpenMP times with sample standard deviation bars. Using mean filtering times, `S(p) = Tserial / Tparallel(p)` and `E(p) = S(p) / p`. Efficiency is exported as a percentage. Sequential and parallel builds use the same `-O2` flags. Timing uses `omp_get_wtime()` and includes all output-row computation, border copies, OpenMP team setup and completion. It excludes allocation, decoding, saving, checksum calculation, resizing and GUI work. Each trial time is a sum of engine intervals, not whole-batch elapsed wall time.

A requested/actual thread-count mismatch or a per-image checksum mismatch stops the benchmark. An interrupted experiment can leave partial CSV data; do not present it as complete. Do not mix experiments from different pass counts, machines or VM settings.

## Run the scaling experiments

Prepare the exact-size datasets first and use the same calibrated pass count for every configuration.

```bash
python3 scripts/benchmark.py --experiment strong --trials 5 --passes 1
python3 scripts/benchmark.py --experiment weak --trials 5 --passes 1
```

Replace `1` with your calibrated pass count. Each experiment records 45 measured trials across the three filters and OpenMP with 1, 2 and 4 threads. The strong experiment uses the fixed 1920 × 1080 set and computes speedup and efficiency relative to one-thread OpenMP. The weak experiment uses the matching dataset size at each thread count and reports the one-thread mean divided by the configuration's mean. A ratio of 1 indicates ideal weak scaling. Run the printed plotting command for each experiment to generate its summary and charts.

## Environment and performance context

The proposal specified Ubuntu 22.04.4 in VirtualBox with 4 vCPUs and 4096 MB RAM. The final report records that the measured benchmarks were collected in a different KVM guest environment. Interpret the reported timings as results from that recorded environment, not as measurements from the proposed VirtualBox setup. At Full HD, two RGB buffers need about 12.4 MB; the complete application uses more. The setup cannot guarantee stall-free behaviour or a particular speedup.

These small convolution kernels have low arithmetic intensity. Scheduling overhead, memory bandwidth, image dimensions, host activity and virtualization may limit speedup. Report what you measure. Offline demo timings are not substitutes for the included DIV2K benchmark results.

## Files to study

| File | Purpose |
|---|---|
| `src/main.c` | Arguments, kernels, sequential/OpenMP loops, timing and JSON results |
| `src/image_io.c` | stb decoder/encoder implementation |
| `gui/app.py` | Tkinter UI, background processing, cancellation, previews and batch CSV |
| `scripts/prepare_dataset.py` | Approved dataset preparation and manifest |
| `scripts/benchmark.py` | Repeated benchmark trials and environment record |
| `scripts/plot_results.py` | Statistical summary and charts |
| `tests/test_project.py` | Independent correctness reference and integration checks |
| `docs/CODE_GUIDE.md` | Algorithm explanations and viva preparation |
| `docs/REPORT_TEMPLATE.md` | Report structure to complete with your real measurements |

## Troubleshooting

- **`gcc`/`make`/Tkinter/PIL missing:** run `bash setup_ubuntu.sh` and read the first failed command.
- **Permission denied launching scripts:** use `bash run_gui.sh`; executable file permissions are not needed for this command.
- **No display / `$DISPLAY` error:** launch from the Ubuntu desktop terminal.
- **Dataset download fails:** download the official ZIP in a browser, then supply `--archive`.
- **Output cannot be saved:** choose a writable folder in your Linux home directory.
- **Not enough memory:** close host/guest applications, keep one job running, and use the prepared images.
- **No speedup:** inspect actual thread counts, workload duration and host load. A slowdown can be a valid measured result.

## Attribution and academic use

AI assisted drafting, implementation and troubleshooting; the project team is responsible for understanding and validating the work. Disclose assistance according to course rules. The included final report presents the measured results and their environment. The bundled stb headers retain their upstream license. Dataset papers and upstream documentation should be cited where used.
