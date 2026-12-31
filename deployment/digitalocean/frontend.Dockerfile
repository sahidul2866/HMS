FROM node:24-alpine AS build
WORKDIR /workspace/frontend
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
COPY deployment/hospitals/saveon.json /workspace/deployment/hospitals/saveon.json
ARG HMS_API_BASE_URL=/api/v1
ENV HMS_API_BASE_URL=$HMS_API_BASE_URL HMS_HOSPITAL_PROFILE=../deployment/hospitals/saveon.json HMS_LIS_INTEGRATION_ENABLED=false
# Preserve the supplied official logo; never publish an empty/recreated mark.
RUN test -s src/assets/hospital/saveon-logo.jpg && npm run build -- --output-hashing=all
FROM nginx:1.30-alpine
RUN apk upgrade --no-cache
COPY deployment/digitalocean/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build /workspace/frontend/dist/mediprofit-frontend/browser /usr/share/nginx/html
EXPOSE 80
