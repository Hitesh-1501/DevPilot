# Provisioning recipe only. NATIVE_BASE_IMAGE must be an administrator-approved digest-pinned image.
ARG NATIVE_BASE_IMAGE
FROM ${NATIVE_BASE_IMAGE}
RUN gcc --version | head -n 1 | grep -F "14.2.0" \
    && g++ --version | head -n 1 | grep -F "14.2.0"
RUN useradd --uid 65532 --no-create-home --shell /usr/sbin/nologin runner
USER 65532:65532
WORKDIR /workspace
