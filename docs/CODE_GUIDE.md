# Code and viva guide

## Filters

All filters operate independently on R, G and B. Blur averages a square neighbourhood with equal weights. The available sizes are 3 × 3, 5 × 5, 7 × 7 and 9 × 9, with 7 × 7 as the default. Sharpening and edge detection use these 3 × 3 kernels.

```text
Sharpen       Edge (absolute response)
 0 -2  0      -1 -1 -1
-2  9 -2      -1  8 -1
 0 -2  0      -1 -1 -1
```

Blur uses integer division (truncation). Sharpening clamps to 0–255. Edge detection takes the absolute Laplacian response per channel, then clamps to 0–255; it produces a colour edge image, not a Sobel magnitude or binary segmentation. Boundary pixels are copied from the input. The Python oracle implements the same documented mathematical rules independently of the C function.

## OpenMP ownership

`row_filter` computes exactly one output row. The sequential loop calls it for every row. The OpenMP loop distributes rows using static scheduling. Input pixels and the kernel are shared/read-only; the output buffer is shared but threads write disjoint rows. Locals such as sum, x, channel and neighbour indices belong to each call and do not need locks. A barrier at region exit guarantees completion before stopping the timer or saving the output.

The `single` construct records actual team size. The source uses `default(none)` to make the shared-variable contract explicit. The sequential branch does not enter an OpenMP parallel region, so it is a genuine serial baseline rather than merely parallel mode with one thread.

## Timing and repeated work

Each pass computes from the same original input. A checksum outside the timer reads the whole output after each pass, making the work observable and providing a consistency signal. A checksum is not a substitute for pixel equality: the test suite compares actual pixel arrays. Filtering time includes parallel setup, the loop and synchronization, but excludes checksum traversal and file operations. Total application elapsed time will be larger.

Benchmarks launch one engine per image and sum those engine-reported intervals. The pass count must be the same for all configurations. Repeated trials measure variability; repeated passes increase the amount of work inside each trial. Neither should be mislabeled as additional unique input images.

## GUI concurrency

Tkinter runs on the main thread. The worker owns the C subprocess and waits for it without blocking Tk. A queue delivers result events; `root.after` drains it. Preview events include an acknowledgement so a fast batch cannot queue unbounded image-preview work. Cancel is an event checked by the worker, which terminates/reaps the engine. Selecting or changing inputs is disabled during an active job.

The GUI creates a unique output directory for each run and writes one CSV row per successfully completed image. It stops on errors, leaving completed results for inspection. Previews are thumbnails; full-resolution output is saved by the engine.

## Recommended student walkthrough

1. Daniyal explains kernels, boundary handling, buffer indexing, the two execution branches and OpenMP sharing.
2. Rafay explains preparation, subprocess arguments, event-loop responsiveness, cancellation and result files.
3. Swap explanations and trace a single image through the whole application.
4. Calculate a 3 × 3 example manually and compare it with the oracle.
5. Reproduce one benchmark graph from raw CSV, explaining its units and median aggregation.
6. Explain why results from this VM cannot be treated as native CPU measurements.
