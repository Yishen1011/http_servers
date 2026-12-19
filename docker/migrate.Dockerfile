# Stage 1: Build the goose binary
FROM golang:1.26.2-alpine AS build

# Pin a specific version or use @latest
RUN CGO_ENABLED=0 go install -ldflags="-s -w" github.com/pressly/goose/v3/cmd/goose@v3.30.2

# Stage 2: Minimal runtime image
FROM alpine:3.22

# Copy the compiled binary from the builder stage
COPY --from=build /go/bin/goose /usr/local/bin/goose

WORKDIR /sql/schema

ENTRYPOINT ["goose"]
CMD ["up"]