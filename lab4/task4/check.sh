#!/bin/bash
# Lab 4, Task 4: start Nginx and Apache, ping both from a third container, and fetch their web pages.
# PAUSE=1 waits for Enter before every step, so that each step can be screenshotted.
cd "$(dirname "$0")"
export COMPOSE_PROGRESS=quiet   # no progress lines of docker compose in the output
show() { printf '\n$ %s\n' "$*"; eval "$*"; }
step() { echo; echo "=================== $*"; if [ -n "${PAUSE:-}" ]; then read -r -p "[Enter]" _; fi; }

step "1. start the Nginx and the Apache container"
show "docker compose up -d nginx apache"
sleep 2
show "docker compose ps --format 'table {{.Name}}\t{{.Image}}\t{{.Status}}'"

step "2. ping Nginx and Apache from a third container"
show "docker compose run --rm client ping -c 3 nginx | tail -4"
show "docker compose run --rm client ping -c 3 apache | tail -4"

step "3. fetch the web pages from the third container"
show "docker compose run --rm client wget -qO- http://nginx | grep '<title>'"
show "docker compose run --rm client wget -qO- http://apache | grep '<title>'"

step "4. stop and remove everything"
show "docker compose down"
