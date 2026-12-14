# syntax=docker/dockerfile:1
ARG RUBY_VERSION=4.0.10
ARG NODE_VERSION=26.10.0
ARG DOCKER_VERSION=29.10.2

FROM node:${NODE_VERSION}-trixie-slim AS portless-build
# This upstream revision adds --bind-all, which is not in the npm release yet.
ADD https://github.com/vercel-labs/portless/archive/c003fa7f71031680d5e789a520e8a47c357d50a9.tar.gz /tmp/portless.tar.gz
WORKDIR /src
RUN tar -xzf /tmp/portless.tar.gz --strip-components=1 && \
    npm install --global corepack@0.36.0 && \
    corepack pnpm install --frozen-lockfile --filter portless... && \
    corepack pnpm --filter portless build && \
    npm pack ./packages/portless --pack-destination /tmp

FROM node:${NODE_VERSION}-trixie-slim AS node
COPY --from=portless-build /tmp/portless-*.tgz /tmp/portless.tgz
RUN npm install --global corepack@0.36.0 /tmp/portless.tgz && \
    rm /tmp/portless.tgz && npm cache clean --force

FROM docker:${DOCKER_VERSION}-cli AS docker-cli
FROM axllent/mailpit:v1.31.3 AS mailpit
FROM node:22-trixie-slim AS azurite
RUN npm install --prefix /opt/azurite --omit=dev --no-audit --no-fund azurite@3.38.0

FROM ruby:${RUBY_VERSION}-slim-trixie AS development

# Use the PostgreSQL project's signed packages for the same Debian release.
RUN apt-get update && \
    apt-get install -y --no-install-recommends ca-certificates curl && \
    curl --fail --silent --show-error --location \
        https://www.postgresql.org/media/keys/ACCC4CF8.asc \
        --output /usr/share/keyrings/postgresql.asc && \
    printf '%s\n' \
        'deb [signed-by=/usr/share/keyrings/postgresql.asc] https://apt.postgresql.org/pub/repos/apt trixie-pgdg main' \
        > /etc/apt/sources.list.d/postgresql.list && \
    apt-get update && \
    apt-get install -y --no-install-recommends \
        chromium file git libstdc++6 openssh-client openssl pdftk-java \
        postgresql-client-18 shared-mime-info sudo tzdata && \
    rm -rf /var/lib/apt/lists/*

COPY --from=node /usr/local/bin/ /usr/local/bin/
COPY --from=node /usr/local/lib/node_modules/ /usr/local/lib/node_modules/
RUN corepack enable yarn && \
    groupadd --gid 1000 app && \
    useradd --uid 1000 --gid app --create-home --shell /bin/bash app && \
    printf '%s\n' 'app ALL=(ALL:ALL) NOPASSWD: ALL' > /etc/sudoers.d/app && \
    chmod 0440 /etc/sudoers.d/app && \
    visudo -c && \
    chown app:app /usr/local/bundle && \
    install -d -o app -g app /home/app/et

ENV HOME=/home/app \
    BROWSER_PATH=/usr/bin/chromium \
    COREPACK_ENABLE_DOWNLOAD_PROMPT=0

WORKDIR /home/app/et

# Bundler runs interactively in this image and may need to compile native gems.
RUN apt-get update && \
    apt-get install -y --no-install-recommends build-essential libpq-dev libyaml-dev && \
    rm -rf /var/lib/apt/lists/*

COPY --from=docker-cli /usr/local/bin/docker /usr/local/bin/docker
COPY --from=docker-cli /usr/local/libexec/docker/cli-plugins/ /usr/local/libexec/docker/cli-plugins/
COPY --from=mailpit /mailpit /usr/local/bin/mailpit
# Run Azurite on the Node major used by its upstream image.
COPY --from=azurite /usr/local/bin/node /opt/azurite/bin/node
COPY --from=azurite /opt/azurite/ /opt/azurite/
RUN gem install foreman -v 0.87.2 --no-document && \
    chown -R app:app /usr/local/bundle && \
    install -d -m 0700 -o app -g app /home/app/.portless && \
    install -d -o app -g app /home/app/.local /home/app/.local/share \
        /home/app/.local/share/azurite

ARG TARGETARCH
ARG KUBECTL_VERSION=v1.37.4
ARG K9S_VERSION=v0.60.0
RUN set -eu; \
    download_dir="$(mktemp -d)"; \
    cd "$download_dir"; \
    kubectl_url="https://dl.k8s.io/release/${KUBECTL_VERSION}/bin/linux/${TARGETARCH}/kubectl"; \
    curl -fsSLO "$kubectl_url"; \
    curl -fsSLO "${kubectl_url}.sha256"; \
    printf '%s  kubectl\n' "$(cat kubectl.sha256)" | sha256sum -c -; \
    k9s_url="https://github.com/derailed/k9s/releases/download/${K9S_VERSION}"; \
    k9s_archive="k9s_Linux_${TARGETARCH}.tar.gz"; \
    curl -fsSLO "${k9s_url}/${k9s_archive}"; \
    curl -fsSLO "${k9s_url}/checksums.sha256"; \
    awk -v archive="$k9s_archive" '$2 == archive' checksums.sha256 | sha256sum -c -; \
    tar -xzf "$k9s_archive" k9s; \
    install -m 0755 kubectl k9s /usr/local/bin/; \
    cd /; \
    rm -rf "$download_dir"

RUN apt-get update && \
    apt-get install -y --no-install-recommends iproute2 iputils-ping net-tools && \
    rm -rf /var/lib/apt/lists/*

USER app

EXPOSE 443
CMD ["sleep", "infinity"]
