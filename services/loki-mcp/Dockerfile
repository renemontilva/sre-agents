# Build stage
FROM golang:1.24-alpine AS builder
RUN apk add --no-cache git

WORKDIR /build
RUN git clone --depth 1 https://github.com/grafana/loki-mcp.git .
RUN CGO_ENABLED=0 go build -o loki-mcp-server ./cmd/server

# Runtime stage
FROM alpine:3.19
RUN apk add --no-cache ca-certificates
COPY --from=builder /build/loki-mcp-server /usr/local/bin/

EXPOSE 8080

ENTRYPOINT ["loki-mcp-server"]
