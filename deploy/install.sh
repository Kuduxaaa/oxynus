#!/usr/bin/env bash
#
# Phantom installer for a Linux server (docs/guides/deploy.md).
#
#   curl -fsSL https://raw.githubusercontent.com/Kuduxaaa/phantom-framework/main/deploy/install.sh | sudo bash
#
# It installs Docker when it is missing, asks for a domain (or uses the
# server's address), generates every secret, writes the configuration to
# /opt/phantom, opens the web ports in an active firewall, starts Phantom
# (PostgreSQL, backend, interface, and Caddy for HTTPS) and prints the
# address and the sign-in token. Running it again keeps the existing
# configuration and data. Afterwards the `phantom` command manages it:
#
#   phantom update      back up, pull the newest images and restart
#   phantom version     the commit the running images were built from
#   phantom rollback [commit]
#                       run the images of an earlier commit (the one
#                       before the last update when none is given)
#   phantom status      containers and health
#   phantom logs        follow the logs
#   phantom token       print the sign-in token
#   phantom backup      save the database, files, certificates and keys
#                       to one archive in /opt/phantom/backups
#   phantom verify <archive>
#                       check that an archive is complete and readable
#   phantom restore <archive>
#                       replace the current data with an archive's
#   phantom uninstall   stop and remove the containers (data is kept;
#                       add --purge to delete the data too)
#
# Options for the first install: --domain <name>, --dir <path>, --proxy-public (publish the intercepting proxy, which then
# asks for its password), --yes (no questions; without --domain the
# server's address is used).

set -euo pipefail

REPO="${PHANTOM_REPO:-Kuduxaaa/phantom-framework}"
REF="${PHANTOM_REF:-main}"
OWNER="${PHANTOM_IMAGE_OWNER:-kuduxaaa}"
RAW="https://raw.githubusercontent.com/${REPO}/${REF}/deploy"

DIR="/opt/phantom"
DOMAIN=""
PROXY_BIND="127.0.0.1"
ASSUME_YES=0
COMMAND="install"
PURGE=0
ARCHIVE=""

bold() { printf '\033[1m%s\033[0m\n' "$*"; }
info() { printf '  %s\n' "$*"; }
warn() { printf '\033[33m  ! %s\033[0m\n' "$*" >&2; }
fail() { printf '\033[31m  x %s\033[0m\n' "$*" >&2; exit 1; }

ask() {
    local prompt="$1" default="${2:-}" answer=""

    if [ "$ASSUME_YES" = 1 ] || [ ! -r /dev/tty ]; then
        printf '%s' "$default"
        return
    fi

    printf '  %s%s: ' "$prompt" "${default:+ [$default]}" > /dev/tty
    read -r answer < /dev/tty || true
    printf '%s' "${answer:-$default}"
}

confirm() {
    [ "$ASSUME_YES" = 1 ] && return 0
    [ -r /dev/tty ] || return 0

    local answer
    printf '  %s [Y/n]: ' "$1" > /dev/tty
    read -r answer < /dev/tty || true
    case "$answer" in [nN]*) return 1 ;; *) return 0 ;; esac
}

parse() {
    while [ $# -gt 0 ]; do
        case "$1" in
            install|update|status|logs|token|backup|version|uninstall) COMMAND="$1" ;;
            rollback) COMMAND="rollback"; case "${2:-}" in ''|-*) ;; *) ARCHIVE="$2"; shift ;; esac ;;
            restore) COMMAND="restore"; ARCHIVE="${2:-}"; shift ;;
            verify) COMMAND="verify"; ARCHIVE="${2:-}"; shift ;;
            --domain) DOMAIN="${2:-}"; shift ;;
            --dir) DIR="${2:-}"; shift ;;
            --proxy-public) PROXY_BIND="0.0.0.0" ;;
            --yes|-y) ASSUME_YES=1 ;;
            --purge) PURGE=1 ;;
            -h|--help) sed -n '2,/^$/p' "$0" 2>/dev/null | sed 's/^# \{0,1\}//'; exit 0 ;;
            *) fail "Unknown option: $1" ;;
        esac
        shift
    done
}

need_root() {
    [ "$(id -u)" -eq 0 ] || fail "Run it as root, for example with sudo."
}

secret() {
    openssl rand -hex 32
}

fernet_key() {
    openssl rand -base64 32 | tr '+/' '-_'
}

public_address() {
    local found
    found="$(ip -4 route get 1.1.1.1 2>/dev/null | awk '{for (i = 1; i < NF; i++) if ($i == "src") print $(i + 1)}' | head -n 1)"
    printf '%s' "${found:-127.0.0.1}"
}

packages() {
    if command -v apt-get > /dev/null; then
        apt-get update -qq && DEBIAN_FRONTEND=noninteractive apt-get install -y -qq "$@" > /dev/null
    elif command -v dnf > /dev/null; then
        dnf install -y -q "$@" > /dev/null
    elif command -v yum > /dev/null; then
        yum install -y -q "$@" > /dev/null
    else
        fail "Install these first: $*"
    fi
}

prerequisites() {
    local missing=()

    for tool in curl openssl; do
        command -v "$tool" > /dev/null || missing+=("$tool")
    done

    if [ "${#missing[@]}" -gt 0 ]; then
        info "Installing ${missing[*]}"
        packages "${missing[@]}"
    fi

    if ! command -v docker > /dev/null; then
        confirm "Docker is not installed. Install it now with Docker's official script?" || fail "Phantom runs in Docker; install it and run this again."
        info "Installing Docker"
        curl -fsSL https://get.docker.com | sh > /dev/null
        systemctl enable --now docker > /dev/null 2>&1 || true
    fi

    docker compose version > /dev/null 2>&1 || fail "Docker Compose v2 is missing; install the docker-compose-plugin package."
    docker info > /dev/null 2>&1 || fail "Docker is installed but not running."
}

fetch() {
    curl -fsSL "${RAW}/$1" -o "${DIR}/$1.new" || fail "Could not download $1 from ${RAW}"
    mv "${DIR}/$1.new" "${DIR}/$1"
}

download() {
    install -d -m 755 "$DIR"
    fetch docker-compose.yml
    fetch Caddyfile
    fetch Caddyfile.ip
    fetch .env.example
    fetch install.sh
    chmod 755 "${DIR}/install.sh"
    ln -sf "${DIR}/install.sh" /usr/local/bin/phantom
}

configure() {
    if [ -f "${DIR}/.env" ]; then
        info "Keeping the existing configuration in ${DIR}/.env"
        return
    fi

    local address caddyfile
    address="$(public_address)"

    if [ -z "$DOMAIN" ]; then
        DOMAIN="$(ask "Domain for Phantom (leave empty to use ${address})" "")"
    fi

    if [ -n "$DOMAIN" ]; then
        caddyfile="Caddyfile"

        local resolved
        resolved="$(getent ahostsv4 "$DOMAIN" 2>/dev/null | awk 'NR == 1 {print $1}')"

        if [ -z "$resolved" ]; then
            warn "${DOMAIN} does not resolve yet. Point its A record at ${address}; HTTPS starts working once it does."
        elif [ "$resolved" != "$address" ]; then
            warn "${DOMAIN} points at ${resolved}, this server looks like ${address}. Check the A record if HTTPS does not start;"
            warn "behind a CDN proxy such as Cloudflare, set the record to DNS only so the certificate can be issued."
        fi
    else
        DOMAIN="$address"
        caddyfile="Caddyfile.ip"
        warn "No domain: Phantom will use https://${address} with a self-signed certificate (the browser asks you to accept it)."
    fi

    umask 077
    cat > "${DIR}/.env" <<EOF
PHANTOM_DOMAIN=${DOMAIN}
PHANTOM_CADDYFILE=${caddyfile}
PHANTOM_IMAGE_OWNER=${OWNER}
PHANTOM_TAG=latest
POSTGRES_PASSWORD=$(secret)
PHANTOM_ACCESS_TOKEN=$(secret)
PHANTOM_CONFIG_KEY=$(fernet_key)
PHANTOM_PROXY_BIND=${PROXY_BIND}
PHANTOM_PROXY_PORT=8080
EOF
    chmod 600 "${DIR}/.env"
    info "Wrote ${DIR}/.env with new secrets (readable by root only). Keep a copy of PHANTOM_CONFIG_KEY somewhere safe."
}

firewall() {
    if command -v ufw > /dev/null && ufw status 2>/dev/null | grep -q "Status: active"; then
        ufw allow 80/tcp > /dev/null
        ufw allow 443/tcp > /dev/null
        ufw allow 443/udp > /dev/null
        info "Opened ports 80 and 443 in ufw"
    elif command -v firewall-cmd > /dev/null && firewall-cmd --state > /dev/null 2>&1; then
        firewall-cmd --permanent --add-service=http --add-service=https > /dev/null
        firewall-cmd --reload > /dev/null
        info "Opened http and https in firewalld"
    fi

    if grep -q '^PHANTOM_PROXY_BIND=0.0.0.0' "${DIR}/.env"; then
        warn "The intercepting proxy is published on port 8080. Open the port in your firewall yourself if you want it reachable."
    fi
}

compose() {
    docker compose --project-directory "$DIR" -f "${DIR}/docker-compose.yml" --env-file "${DIR}/.env" "$@"
}

wait_healthy() {
    local state=""

    for _ in $(seq 1 60); do
        state="$(docker inspect --format '{{.State.Health.Status}}' "$(compose ps -q backend)" 2>/dev/null || true)"
        [ "$state" = "healthy" ] && return 0
        sleep 5
    done

    compose logs --tail 60 backend >&2 || true
    fail "The backend did not become healthy within 5 minutes; the log is above."
}

value() {
    grep "^$1=" "${DIR}/.env" | head -n 1 | cut -d= -f2-
}

start() {
    info "Pulling images"
    compose pull --quiet
    info "Starting Phantom"
    compose up -d --remove-orphans
    wait_healthy
}

backup() {
    local stamp work archive
    stamp="$(date -u +%Y%m%d-%H%M%S)"
    work="$(mktemp -d)"
    archive="${DIR}/backups/phantom-${stamp}.tar.gz"

    mkdir -p "${DIR}/backups"
    chmod 700 "${DIR}/backups"

    info "Dumping the database"
    compose exec -T db pg_dump --username phantom --no-owner phantom > "${work}/database.sql"
    info "Copying files, certificates and plugins"
    compose exec -T backend tar -C /data -cf - ca files plugins > "${work}/data.tar"
    cp "${DIR}/.env" "${work}/env"

    umask 077
    tar -C "$work" -czf "$archive" database.sql data.tar env
    rm -rf "$work"

    info "Saved ${archive} ($(du -h "$archive" | cut -f1))."
    info "It holds the encryption key and the token: keep it as private as ${DIR}/.env."
}

verify() {
    [ -n "$ARCHIVE" ] && [ -f "$ARCHIVE" ] || fail "Name the archive to check: phantom verify <file>."

    local work dump
    work="$(mktemp -d)"
    VERIFY_DIR="$work"
    trap 'rm -rf "${VERIFY_DIR:-}"' EXIT

    tar -C "$work" -xzf "$ARCHIVE" database.sql data.tar env 2>/dev/null || fail "${ARCHIVE} is not a complete Phantom backup (database.sql, data.tar and env are needed)."

    dump="${work}/database.sql"
    grep -q '^-- PostgreSQL database dump' "$dump" || fail "database.sql is not a PostgreSQL dump."
    grep -q '^-- PostgreSQL database dump complete' "$dump" || fail "database.sql ends early: the dump is incomplete."
    grep -q 'CREATE TABLE public.alembic_version' "$dump" || fail "database.sql has no Phantom schema."
    tar -tf "${work}/data.tar" > /dev/null || fail "data.tar cannot be read."
    grep -q '^PHANTOM_CONFIG_KEY=.' "${work}/env" || fail "The archive has no encryption key: stored secrets could not be read after a restore."

    info "${ARCHIVE} is complete:"
    info "  database   $(grep -c '^COPY public\.' "$dump") tables with data, $(du -h "$dump" | cut -f1)"
    info "  files      $(tar -tf "${work}/data.tar" | grep -vc '/$') entries"
    info "  sha256     $(sha256sum "$ARCHIVE" | cut -d' ' -f1)"
}

restore() {
    [ -n "$ARCHIVE" ] && [ -f "$ARCHIVE" ] || fail "Name the archive to restore: phantom restore <file>."
    confirm "Replace ALL current Phantom data with ${ARCHIVE}?" || exit 0

    local work key token
    work="$(mktemp -d)"
    tar -C "$work" -xzf "$ARCHIVE" database.sql data.tar env || fail "${ARCHIVE} is not a Phantom backup."

    info "Stopping the backend"
    compose stop backend > /dev/null

    info "Restoring the database"
    compose exec -T db psql --quiet --username phantom --dbname postgres -c "DROP DATABASE IF EXISTS phantom WITH (FORCE)" -c "CREATE DATABASE phantom OWNER phantom" > /dev/null
    compose exec -T db psql --quiet --username phantom --dbname phantom -v ON_ERROR_STOP=1 < "${work}/database.sql" > /dev/null

    info "Restoring files, certificates and plugins"
    compose run --rm --no-deps -T --entrypoint sh backend -c 'rm -rf /data/ca/* /data/files/* /data/plugins/* && tar -C /data -xf -' < "${work}/data.tar"

    key="$(grep '^PHANTOM_CONFIG_KEY=' "${work}/env" | cut -d= -f2-)"
    token="$(grep '^PHANTOM_ACCESS_TOKEN=' "${work}/env" | cut -d= -f2-)"
    [ -n "$key" ] && sed -i "s|^PHANTOM_CONFIG_KEY=.*|PHANTOM_CONFIG_KEY=${key}|" "${DIR}/.env"
    [ -n "$token" ] && sed -i "s|^PHANTOM_ACCESS_TOKEN=.*|PHANTOM_ACCESS_TOKEN=${token}|" "${DIR}/.env"
    rm -rf "$work"

    info "Starting Phantom"
    compose up -d > /dev/null
    wait_healthy
    info "Restored. The encryption key and sign-in token are the backup's; the domain and database password stay this server's."
}

revision() {
    local container
    container="$(compose ps -q backend 2>/dev/null || true)"
    [ -n "$container" ] || return 0
    docker inspect --format '{{ index .Config.Labels "org.opencontainers.image.revision" }}' "$container" 2>/dev/null || true
}

set_value() {
    if grep -q "^$1=" "${DIR}/.env"; then
        sed -i "s|^$1=.*|$1=$2|" "${DIR}/.env"
    else
        printf '%s=%s\n' "$1" "$2" >> "${DIR}/.env"
    fi
}

summary() {
    printf '\n'
    bold "Phantom is running."
    info "Open:        https://$(value PHANTOM_DOMAIN)"
    info "Sign in with this token (also: phantom token):"
    info "             $(value PHANTOM_ACCESS_TOKEN)"
    info "Proxy:       $(value PHANTOM_PROXY_BIND):$(value PHANTOM_PROXY_PORT), user phantom, password in Proxy settings"
    info "             (from your computer: ssh -L 8080:127.0.0.1:8080 <this server>)"
    info "Manage:      phantom update | version | rollback | status | logs | token | backup | restore | uninstall"
}

main() {
    parse "$@"

    case "$COMMAND" in
        install)
            need_root
            bold "Installing Phantom into ${DIR}"
            prerequisites
            download
            configure
            firewall
            start
            summary
            ;;
        update)
            need_root
            [ -f "${DIR}/.env" ] || fail "Phantom is not installed in ${DIR}."
            bold "Updating Phantom"
            previous="$(revision)"

            if [ -n "$(compose ps -q backend 2>/dev/null)" ]; then
                backup
            else
                warn "Phantom is not running, so no backup was taken before the update."
            fi

            download

            if [ -n "$previous" ]; then
                set_value PHANTOM_PREVIOUS "$previous"
            fi

            set_value PHANTOM_TAG latest
            start
            info "Updated to $(revision || echo latest)${previous:+ from ${previous}}. Go back with: phantom rollback"
            ;;
        version)
            current="$(revision)"
            info "Running: ${current:-unknown} (tag $(value PHANTOM_TAG))"

            if [ -n "$(value PHANTOM_PREVIOUS)" ]; then
                info "Before the last update: $(value PHANTOM_PREVIOUS)"
            fi
            ;;
        rollback)
            need_root
            target="${ARCHIVE:-$(value PHANTOM_PREVIOUS)}"
            [ -n "$target" ] || fail "Name the commit to go back to: phantom rollback <commit>."
            [[ "$target" =~ ^[0-9a-f]{7,40}$ ]] || fail "A commit is 7 to 40 hexadecimal characters."
            confirm "Run the images of ${target}? Migrations of a newer version stay in the database." || exit 0
            set_value PHANTOM_TAG "$target"
            start
            info "Running ${target}. Return to the newest with: phantom update"
            ;;
        status)
            compose ps
            ;;
        logs)
            compose logs -f --tail 100
            ;;
        token)
            need_root
            value PHANTOM_ACCESS_TOKEN
            ;;
        backup)
            need_root
            backup
            ;;
        restore)
            need_root
            restore
            ;;
        verify)
            verify
            ;;
        uninstall)
            need_root
            confirm "Stop and remove Phantom's containers?" || exit 0

            if [ "$PURGE" = 1 ]; then
                confirm "Also delete ALL Phantom data (database, files, certificates)? This cannot be undone." || exit 0
                compose down --volumes
                rm -rf "$DIR"
                info "Phantom and its data are removed."
            else
                compose down
                info "Containers removed; data and ${DIR}/.env are kept. Run the installer again to start it."
            fi

            rm -f /usr/local/bin/phantom
            ;;
    esac
}

main "$@"
