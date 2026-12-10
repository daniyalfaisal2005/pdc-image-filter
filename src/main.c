/* Course implementation: per-row RGB convolution with a sequential baseline. */
#include <errno.h>
#include <limits.h>
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <omp.h>
#define STBI_MAX_DIMENSIONS 16384
#include "stb_image.h"
#include "stb_image_write.h"

static int positive(const char *s, int max) {
    char *end; errno = 0;
    long n = strtol(s, &end, 10);
    return errno || !*s || *end || n < 1 || n > max ? -1 : (int)n;
}

/* Every output row has one owner. Input is immutable. Border pixels are copied.
   All accumulator/index variables below are automatic, hence private per call. */
static void row_filter(const unsigned char *in, unsigned char *out, int w,
                       int h, int y, const int *kernel, int radius, int divisor, int edge) {
    int size = 2 * radius + 1;
    for (int x = 0; x < w; ++x) {
        size_t p = ((size_t)y * w + x) * 3;
        for (int c = 0; c < 3; ++c) {
            if (x < radius || y < radius || x >= w-radius || y >= h-radius) {
                out[p+c] = in[p+c]; continue;
            }
            int sum = 0;
            for (int dy = -radius; dy <= radius; ++dy)
                for (int dx = -radius; dx <= radius; ++dx)
                    sum += kernel[(dy+radius)*size+dx+radius] *
                           in[((size_t)(y+dy)*w+x+dx)*3+c];
            if (edge && sum < 0) sum = -sum;
            sum /= divisor;
            out[p+c] = (unsigned char)(sum < 0 ? 0 : sum > 255 ? 255 : sum);
        }
    }
}

static void usage(void) {
    fprintf(stderr, "Usage: image_filter --input FILE [--output FILE.png] "
        "--filter blur|sharpen|edge --mode sequential|parallel "
        "[--threads 1|2|4] [--passes N] [--blur-size 3|5|7|9 (default 7)]\n");
}

int main(int argc, char **argv) {
    const char *input=NULL, *output=NULL, *filter=NULL, *mode=NULL;
    int threads=1, passes=1, blur_size=0;
    for (int i=1; i<argc; ++i) {
        if (!strcmp(argv[i], "--help")) { usage(); return 0; }
        if (i+1 >= argc) { usage(); return 2; }
        const char *key=argv[i], *value=argv[++i];
        if (!strcmp(key,"--input")) input=value;
        else if (!strcmp(key,"--output")) output=value;
        else if (!strcmp(key,"--filter")) filter=value;
        else if (!strcmp(key,"--mode")) mode=value;
        else if (!strcmp(key,"--threads")) threads=positive(value,4);
        else if (!strcmp(key,"--blur-size")) blur_size=positive(value,9);
        else if (!strcmp(key,"--passes")) passes=positive(value,100000);
        else { usage(); return 2; }
    }
    if (!input || !filter || !mode || (threads!=1 && threads!=2 && threads!=4)
        || passes<1 || (strcmp(mode,"sequential") && strcmp(mode,"parallel"))) {
        usage(); return 2;
    }
    if (blur_size && (strcmp(filter,"blur") ||
        (blur_size!=3 && blur_size!=5 && blur_size!=7 && blur_size!=9))) {
        fprintf(stderr,"--blur-size requires the blur filter and a size of 3, 5, 7 or 9.\n");
        return 2;
    }
    int blur[81];
    static const int sharpen[9]={0,-2,0,-2,9,-2,0,-2,0};
    static const int edge_kernel[9]={-1,-1,-1,-1,8,-1,-1,-1,-1};
    const int *kernel=NULL; int radius=1, divisor=1, edge=0;
    if (!strcmp(filter,"blur")) {
        if (!blur_size) blur_size=7;
        radius=blur_size/2;
        divisor=blur_size*blur_size;
        for (int i=0; i<divisor; ++i) blur[i]=1;
        kernel=blur;
    }
    else if (!strcmp(filter,"sharpen")) kernel=sharpen;
    else if (!strcmp(filter,"edge")) { kernel=edge_kernel; edge=1; }
    else { fprintf(stderr,"Unknown filter\n"); return 2; }
    int w,h,channels;
    if (!stbi_info(input,&w,&h,&channels) || w<1 || h<1 ||
        (uint64_t)w*(uint64_t)h > 40000000ULL || w>INT_MAX/3) {
        fprintf(stderr,"Unreadable image or input exceeds 40 million pixels. Prepare/resize it first.\n"); return 3;
    }
    unsigned char *in=stbi_load(input,&w,&h,&channels,3);
    if (!in) { fprintf(stderr,"Image decode failed: %s\n",stbi_failure_reason()); return 3; }
    size_t bytes=(size_t)w*h*3;
    unsigned char *out=malloc(bytes);
    if (!out) { stbi_image_free(in); fprintf(stderr,"Allocation failed\n"); return 4; }
    /* Touch pages before timing to avoid measuring output allocation/page faults. */
    memset(out,0,bytes);
    int actual=1, parallel=!strcmp(mode,"parallel");
    omp_set_dynamic(0);
    double seconds=0;
    volatile uint64_t observed=0;
    for (int pass=0; pass<passes; ++pass) {
        double start=omp_get_wtime();
        if (parallel) {
            #pragma omp parallel num_threads(threads) default(none) shared(in,out,w,h,kernel,radius,divisor,edge,actual)
            {
                #pragma omp single
                actual=omp_get_num_threads();
                #pragma omp for schedule(static)
                for (int y=0; y<h; ++y) row_filter(in,out,w,h,y,kernel,radius,divisor,edge);
            }
        } else {
            for (int y=0; y<h; ++y) row_filter(in,out,w,h,y,kernel,radius,divisor,edge);
        }
        seconds += omp_get_wtime()-start;
        /* Make each pass observable outside the timed interval. */
        uint64_t checksum=0;
        for (size_t i=0;i<bytes;++i) checksum += out[i];
        observed += checksum;
    }
    int ok=!output || stbi_write_png(output,w,h,3,out,w*3);
    if (!ok) fprintf(stderr,"Cannot save output PNG: %s\n",output);
    char blur_metadata[32]="";
    if (blur_size) snprintf(blur_metadata,sizeof blur_metadata,"\"blur_size\":%d,",blur_size);
    if (ok) printf("{%s\"filter\":\"%s\",\"mode\":\"%s\",\"width\":%d,\"height\":%d,"
        "\"requested_threads\":%d,\"actual_threads\":%d,\"passes\":%d,"
        "\"filter_seconds\":%.9f,\"checksum\":%llu,\"status\":\"ok\"}\n",
        blur_metadata,filter,mode,w,h,parallel?threads:1,actual,passes,seconds,(unsigned long long)observed);
    free(out); stbi_image_free(in); return ok?0:5;
}
