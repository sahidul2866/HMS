FROM postgres:17-alpine
# Keep the maintained PostgreSQL 17 image, apply current OS security fixes,
# and omit the unused root-user switcher: this image starts as postgres.
RUN apk upgrade --no-cache && rm -f /usr/local/bin/gosu
USER postgres
