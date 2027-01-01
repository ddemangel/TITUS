# The build context contains the checked CLI, runtimes and licences only.
FROM debian:trixie-slim
ARG REVISION
LABEL org.opencontainers.image.source="https://github.com/ddemangel/TITUS" \
      org.opencontainers.image.title="TITUS" \
      org.opencontainers.image.description="Native TITUS compiler and CLI with SQLite, signed orders and local demos" \
      org.opencontainers.image.version="0.15.1" \
      org.opencontainers.image.revision="${REVISION}" \
      org.opencontainers.image.licenses="MIT"
COPY bin/titus /usr/local/bin/titus
COPY lib/titus /usr/local/lib/titus
COPY LICENSE /usr/share/doc/titus/copyright
COPY licenses /usr/share/doc/titus/licenses
WORKDIR /work
USER 65532:65532
ENTRYPOINT ["/usr/local/bin/titus"]
CMD ["play"]
