# Provisioning recipe only. GO_BASE_IMAGE must be an administrator-approved digest-pinned image.
ARG GO_BASE_IMAGE
FROM ${GO_BASE_IMAGE}
RUN test "$(go version)" = "go version go1.24.1 linux/amd64"
RUN useradd --uid 65532 --no-create-home --shell /usr/sbin/nologin runner
USER 65532:65532
WORKDIR /workspace
