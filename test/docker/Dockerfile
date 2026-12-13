# Tools only. The repo is streamed in at run time, so this image never holds a copy of it.
# python:3.13.18-slim-trixie, published 2026-11-28. When you update it, pick a release at least
# 14 days old.
FROM python@sha256:168d3a5d10f2152f8e8d77b6843ac82c22a846cfefeef7afdf9aa630404e82a7 AS without-gpg

RUN apt-get update \
  && apt-get install -y --no-install-recommends bash ca-certificates git procps vim-tiny zsh \
  && rm -rf /var/lib/apt/lists/*

RUN useradd --create-home --shell /bin/zsh tester
USER tester
WORKDIR /home/tester

FROM without-gpg AS with-gpg
USER root
RUN apt-get update \
  && apt-get install -y --no-install-recommends gnupg \
  && rm -rf /var/lib/apt/lists/*
USER tester
