FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive \
    LANG=C.UTF-8 \
    LC_ALL=C.UTF-8

RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      openssl xz-utils curl squashfs-tools zstd \
      bc \
      bison \
      build-essential \
      ca-certificates \
      cpio \
      device-tree-compiler \
      file \
      flex \
      gawk \
      gettext \
      git \
      libdw-dev \
      libelf-dev \
      libncurses-dev \
      libssl-dev \
      python3 \
      python3-dev \
      python3-setuptools \
      rsync \
      swig \
      time \
      unzip \
      wget \
      xsltproc \
      zlib1g-dev \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /work
