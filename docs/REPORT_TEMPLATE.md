# Parallel Image Filtering Using OpenMP — report worksheet

Group: Daniyal Faisal (23K-0629), Muhammad Rafay Khan (23K-0689). PDC, Section E.

This worksheet is deliberately not a completed performance report. Fill in the sections after running the project on the actual Ubuntu VM.

## Objective and scope

Explain RGB blur, sharpening and edge detection, sequential versus shared-memory execution, the GUI and the bounded-memory batch workflow.

## Implementation

Describe the exact kernels and rounding/clamping/border rules from CODE_GUIDE.md. Include relevant pseudocode, row ownership, shared/private variables and the GUI–engine interface. Cite external libraries and disclose assistance as required by the course.

## Dataset and environment

Record DIV2K IDs 0801–0820, resizing method, actual prepared dimensions/pixel total, file manifest, CPU, host RAM, guest RAM, virtual CPUs, Ubuntu version, GCC version, compiler flags and relevant host activity.

## Correctness

Record the command and outcome of `make test`. Describe the independent reference, tiny/non-square images, channel conversion and error cases. Add your manual visual inspection of all three filters.

## Experimental method

Document warm-up, five measured trials, sequential/1/2/4-thread configurations, pass count, timing boundary and mean time, sample standard deviation and supplementary median. Explain how the workload meets the course requirement without excessive memory use.

## Results

Insert measured tables from summary.csv and all three filters' performance charts. Calculate speedup and efficiency from mean times. State whether more threads helped and discuss overhead, memory traffic and virtualization. Report slowdowns alongside speedups. For strong scaling, fix the 20 center-cropped 1920 × 1080 images and pass count. For weak scaling, use 960 × 540, 960 × 1080 and 1920 × 1080 at 1, 2 and 4 OpenMP threads, and divide the one-thread mean by each configuration’s mean.

## Limitations and conclusion

Discuss host/VM memory pressure, virtual CPU scheduling, small kernels, per-image subprocess execution and workload representativeness. Distinguish observations from hypotheses and do not claim guaranteed speedup.

## References

- E. Agustsson and R. Timofte. NTIRE 2017 Challenge on Single Image Super-Resolution: Dataset and Study. IEEE CVPR Workshops, 2017.
- R. Timofte et al. NTIRE 2017 Challenge on Single Image Super-Resolution: Methods and Results. IEEE CVPR Workshops, 2017.
- DIV2K: https://data.vision.ee.ethz.ch/cvl/DIV2K/
- stb: https://github.com/nothings/stb (see bundled license and provenance).
- OpenMP/GCC: https://gcc.gnu.org/onlinedocs/libgomp/Enabling-OpenMP.html
- Tkinter: https://docs.python.org/3/library/tkinter.html
