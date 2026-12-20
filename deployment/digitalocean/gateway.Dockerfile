FROM golang:1.27.5-alpine AS build
RUN apk add --no-cache git ca-certificates
ENV CGO_ENABLED=0 GOTOOLCHAIN=local
WORKDIR /src
RUN git clone --depth 1 --branch v2.11.9 https://github.com/caddyserver/caddy.git . \
    && go get golang.org/x/net@v0.64.0 github.com/klauspost/compress@v1.20.2 \
    && go build -trimpath -ldflags="-s -w" -o /caddy ./cmd/caddy
FROM caddy:2.11.9-alpine
RUN apk upgrade --no-cache
COPY --from=build /caddy /usr/bin/caddy
