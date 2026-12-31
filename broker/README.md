# Broker

The Community Edition broker is [Antares Core](https://github.com/antares-intelligence-org/antares-core) v0.1.0, an NGSI-LD context broker written in Rust. `broker/Dockerfile` builds it from commit `4ef982cbc23c7b08ae8821f4c8f8c4db831044de` for linux/amd64 or linux/arm64.

```bash
docker compose build broker
docker compose up -d broker
curl -sS http://127.0.0.1:1026/health
```

## Storage

Antares Core stores current entities, subscriptions, and temporal history in an embedded SQLite database at `/data/antares-core.db`. Compose persists this file in the named volume `antares-core-data`. Every write is synchronized to disk, and temporal recording is enabled. `docker compose down` keeps the volume; `docker compose down -v` deletes it.

## Network and health

Other Compose services reach the broker at `http://broker:1026`. On the host, the broker is published only on `127.0.0.1`. Change the host port with `ANTARES_CE_BROKER_PORT`.

Antares Core v0.1.0 has no built-in authentication. Keep its port on loopback or behind an authenticating proxy.

The container health check calls `GET http://127.0.0.1:1026/health` and requires `"status": "UP"`. Entities are available at `/ngsi-ld/v1/entities`.

## JSON-LD contexts

Remote context fetching is disabled (`ANTARES_REMOTE_CONTEXTS=false`). Services include the generated context from `web/public/context/antares-ce-context.jsonld` inline in every NGSI-LD write. For GET requests, which have no body, the shared client registers the same context through the broker's `/ngsi-ld/v1/jsonldContexts` API and refers to that stored document in a `Link` header. The broker resolves stored contexts locally.

## Build

Compose builds the broker as `ghcr.io/scientixai/antares-ce-broker:local` by default. Set `ANTARES_CE_BROKER_IMAGE` to use a different image name or tag. Compose still builds that image when you run `docker compose build` or `docker compose up --build`. `ANTARES_CE_VERSION` controls the tags of the other Community Edition images.

```bash
docker build -t antares-ce-broker:local broker
ANTARES_CE_BROKER_IMAGE=antares-ce-broker:local docker compose up -d
```

To build for both supported platforms and push to a registry you control:

```bash
docker buildx build --platform linux/amd64,linux/arm64 -t antares-ce-broker:local --push broker
```

The image includes the Antares Core license and notice files in `/usr/share/licenses/antares-core/`.
