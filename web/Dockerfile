FROM node:22-alpine AS build_stage

WORKDIR /app

ENV PNPM_HOME="/pnpm" \
    PATH="/pnpm:$PATH"

RUN corepack enable

COPY ./web/package.json ./web/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

COPY ./web/ ./
RUN pnpm build


FROM nginx:1.27-alpine AS runtime_stage

COPY ./web/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=build_stage /app/dist /usr/share/nginx/html
