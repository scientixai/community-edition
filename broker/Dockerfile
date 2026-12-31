# Antares Core NGSI-LD broker, built from a pinned source commit.
FROM rust:1.100.0-slim-bookworm AS build

ARG ANTARES_CORE_COMMIT=4ef982cbc23c7b08ae8821f4c8f8c4db831044de

RUN apt-get update \
    && apt-get install -y --no-install-recommends build-essential ca-certificates git pkg-config \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /src
RUN git init -q \
    && git remote add origin https://github.com/antares-intelligence-org/antares-core.git \
    && git fetch --depth 1 origin "$ANTARES_CORE_COMMIT" \
    && git checkout -q --detach FETCH_HEAD \
    && test "$(git rev-parse HEAD)" = "$ANTARES_CORE_COMMIT"

RUN ANTARES_GIT_COMMIT="$ANTARES_CORE_COMMIT" cargo build --release --locked

FROM debian:bookworm-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends ca-certificates curl \
    && rm -rf /var/lib/apt/lists/* \
    && mkdir -p /data \
    && chown 10001:10001 /data

COPY --from=build /src/target/release/antares-core /usr/local/bin/antares-core
COPY --from=build /src/LICENSE /src/NOTICE /usr/share/licenses/antares-core/
COPY --from=build /src/contexts/README.md /usr/share/licenses/antares-core/contexts/README.md

ENV ANTARES_BIND=0.0.0.0:1026 \
    ANTARES_STORE=sqlite \
    ANTARES_DATA_FILE=/data/antares-core.db \
    ANTARES_FSYNC=true \
    ANTARES_TEMPORAL_RECORD=true \
    ANTARES_REMOTE_CONTEXTS=false \
    RUST_LOG=info

VOLUME ["/data"]
USER 10001:10001
EXPOSE 1026

HEALTHCHECK --interval=10s --timeout=5s --start-period=10s --retries=12 \
  CMD curl -fsS --max-time 3 http://127.0.0.1:1026/health | grep -Eq '"status"[[:space:]]*:[[:space:]]*"UP"'

ENTRYPOINT ["/usr/local/bin/antares-core"]
