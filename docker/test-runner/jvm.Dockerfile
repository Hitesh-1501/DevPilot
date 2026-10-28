# Provisioning recipe only. JVM_BASE_IMAGE must be an administrator-approved digest-pinned image.
ARG JVM_BASE_IMAGE
FROM ${JVM_BASE_IMAGE}
RUN test "$(javac -version 2>&1)" = "javac 21.0.6" \
    && kotlinc -version 2>&1 | grep -F "kotlinc-jvm 2.1.10"
RUN useradd --uid 65532 --no-create-home --shell /usr/sbin/nologin runner
USER 65532:65532
WORKDIR /workspace
