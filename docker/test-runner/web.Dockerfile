# The administrator must supply a digest-pinned Node 22.14.0 base, for example:
# docker build --build-arg NODE_BASE_IMAGE=node:22.14.0-slim@sha256:<verified> ...
ARG NODE_BASE_IMAGE
FROM ${NODE_BASE_IMAGE}

RUN test "$(node --version)" = "v22.14.0" \
    && npm install --global typescript@5.6.3 \
    && test "$(tsc --version)" = "Version 5.6.3" \
    && useradd --uid 65532 --no-create-home --shell /usr/sbin/nologin runner

USER 65532:65532
WORKDIR /workspace
