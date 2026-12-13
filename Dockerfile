# start a stage with build as its name
FROM golang:1.26.2-alpine AS build

# set working directory
WORKDIR /src
COPY go.mod go.sum ./
RUN go mod download
COPY . .
RUN CGO_ENABLED=0 go build -trimpath -ldflags="-s -w" -o /out/http_servers ./

FROM alpine:3.22

RUN addgroup -S http_servers && adduser -S -G http_servers http_servers
WORKDIR /app
COPY --from=build --chown=http_servers:http_servers /out/http_servers ./http_servers
COPY --chown=http_servers:http_servers assets ./assets
COPY --chown=http_servers:http_servers index.html ./

USER http_servers
EXPOSE 8080
CMD ["./http_servers"]
