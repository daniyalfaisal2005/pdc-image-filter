FROM ubuntu:24.04
ENV DEBIAN_FRONTEND=noninteractive
RUN apt-get update && apt-get install -y --no-install-recommends build-essential python3 python3-tk python3-pil python3-pil.imagetk python3-matplotlib xvfb xauth && rm -rf /var/lib/apt/lists/*
WORKDIR /project
COPY . .
RUN make && make test
CMD ["bash", "tests/linux_smoke.sh"]
