# Provisioning recipe only. RUST_BASE_IMAGE must be an administrator-approved digest-pinned image.
ARG RUST_BASE_IMAGE
FROM ${RUST_BASE_IMAGE}
RUN test "$(rustc --version)" = "rustc 1.85.0 (4d91de4e4 2025-02-17)"
RUN useradd --uid 65532 --no-create-home --shell /usr/sbin/nologin runner
USER 65532:65532
WORKDIR /workspace
