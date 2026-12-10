# Verification record

## Environment

The project was compiled and tested in an isolated Ubuntu 24.04 Linux container with GCC 13 and Python 3.12. The integration run was limited to 4 CPUs and 4 GB of memory. Tkinter was tested using an Xvfb virtual display.

This confirms Linux build and functional behaviour in that environment. It does not measure the student's i5-1035G1 VirtualBox VM, and container demo timings are not final project performance results.

## Passed checks

- GCC build with `-O2 -std=c11 -Wall -Wextra -Wpedantic -fopenmp`.
- Independent Python reference comparisons: 5 image sizes × 3 filters × 4 execution configurations, including 1/2/4 OpenMP threads and the sequential branch.
- Three repeated passes per comparison, with exact output pixel equality and checksum verification.
- Grayscale and RGBA conversion.
- Invalid command-line arguments, missing/corrupt images and unwritable output paths.
- Synthetic dataset ZIP selection for IDs 0801–0820, exact aspect-preserving output dimensions and manifest creation.
- Benchmark integration: all 3 filters × 4 configurations × 2 measured trials, plus warm-ups, using the three offline demo images.
- Summary CSV generation and all three performance-chart files.
- Actual Tkinter event-loop test: three-image parallel edge-filter batch, previews, CSV/output creation, followed by a sequential blur batch in the same window.

## Still to do on the actual laptop

- Download and prepare the real DIV2K validation subset. The remote archive was not bundled or fully downloaded during these tests.
- Run `make test` after setup on the VM.
- Manually check window appearance, cancellation and file dialogs in the Ubuntu desktop.
- Check host/guest memory pressure during a batch.
- Calibrate pass count, then collect five measured trials per configuration for the report.
- Complete the report worksheet using those measured results.
