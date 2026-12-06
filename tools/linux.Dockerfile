# SPDX-License-Identifier: GPL-3.0-or-later
#
# The Linux host tools/linux runs commands on: Debian with the host
# requirements of docs/development.md#host-requirements and nothing else of
# the toolkit's (tools/bootstrap builds that, as on any host). Xvfb is only
# here to try windowed sessions without a display.
FROM debian:trixie-slim@sha256:8aa5a7bf5a1955bddbe7d74fcdd0b91ab30e74362a8b73af672b0481b35b44a0

RUN apt-get update && apt-get install -y --no-install-recommends \
        build-essential ca-certificates curl git xz-utils \
        libx11-dev libxext-dev libxcursor-dev libxi-dev libxfixes-dev libxrandr-dev libxss-dev \
        libwayland-dev libegl-dev libxkbcommon-dev libdecor-0-dev \
        libasound2-dev libpulse-dev libpipewire-0.3-dev \
        xvfb xauth \
    && rm -rf /var/lib/apt/lists/*

# The user running tools/linux, so files written to the mounted checkout are
# theirs. Its ids may already be taken in Debian (macOS's staff group is 20).
ARG UID=1000
ARG GID=1000
RUN groupadd -o -g "$GID" maniac && useradd -o -m -u "$UID" -g "$GID" maniac \
    && mkdir -p /work/toolchain /work/build /work/runs \
    && chown "$UID:$GID" /work/toolchain /work/build /work/runs

USER maniac
ENV PYTHONDONTWRITEBYTECODE=1
WORKDIR /work
