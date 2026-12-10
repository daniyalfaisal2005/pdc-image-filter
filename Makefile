CC = gcc
CFLAGS = -O2 -std=c11 -Wall -Wextra -Wpedantic -fopenmp
CPPFLAGS = -isystem third_party
LDLIBS = -lm

.PHONY: all test gui clean
all: bin/image_filter

bin/image_filter: src/main.c src/image_io.c third_party/stb_image.h third_party/stb_image_write.h
	mkdir -p bin
	$(CC) $(CPPFLAGS) $(CFLAGS) src/main.c src/image_io.c -o $@ $(LDLIBS)

test: all
	python3 tests/test_project.py

gui: all
	python3 gui/app.py

clean:
	rm -f bin/image_filter
