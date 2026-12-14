# et-full-system-servers
This repository contains the 5 submodules for employment tribunals along with
the relevant docker compose files to run them all together.

## Cloning

### If you have not cloned yet

If you are reading this before you clone, simply run


```bash
git clone --recurse-submodules <<THE URL FOR THIS REPO>>
```

### If you have already cloned without submodules

If you read this after you cloned and did not include submodules, don't
panic - just run

```bash
git submodule update --init
```

then

```bash
cd <directory that you cloned into>
```
## Running

### Run the full stack with Caddy and Foreman

In the devcontainer, start the stack from the repository root.

```bash
bin/dev
```

PostgreSQL is supplied by the environment. To install dependencies and prepare
the databases separately, run `bin/bootstrap`. After that, restart just the
processes with `foreman start -d "$PWD" -e /dev/null -f .devcontainer/Procfile`. Press
Ctrl-C to stop the stack.

To use live reload for styling work, start the stack with `bin/dev --vite et1`
(or `et3`). It starts the selected app alongside its own Vite process, with a
port assigned for that session. The browser still uses the app's HTTPS URL.
Regular stack runs build assets on demand without looking for another project's
Vite server.

#### Debug a running app in RubyMine

1. Leave the normal stack running.
2. Create a **Ruby** configuration for `bin/debug-web` with script arguments
   `et1 --caddy` and the repository root as its working directory. Use the same
   Ruby interpreter as the stack. Disable Bundler for the launcher and turn off
   **Attach to sub-processes automatically while debugging**.
3. Click **Debug** and open the same ET1 URL. Add `--vite` if you want live reload
   in the debug session.

The launcher switches Caddy to the debug process on a free port. On normal
shutdown it removes that route, so the original server takes over again. Other
apps that call a service directly by port continue to reach the original server.

#### Devcontainer URLs

Caddy listens on HTTPS port 443, published on the host loopback interface.
The host's port 443 must be available when the devcontainer starts.
Inside the devcontainer, the same hostnames resolve to loopback and HTTP
redirects to HTTPS. `bin/bootstrap` installs the local CA in the container's
trust store for Ruby and other system clients.

| HTTPS hostname | Port inside the devcontainer |
| --- | ---: |
| `api.localhost` | 8080 |
| `et1.localhost` | 8081 |
| `et3.localhost` | 8083 |
| `admin.localhost` | 8084 |
| `mail.localhost` | 8025 |
| `blob.localhost` | 10000 |
| `acas.localhost` | 9000 |
| `ccd.localhost` (also `et-ccd.localhost`) | 9100 |
| `notify.localhost` | 9200 |

Mailpit accepts SMTP on `127.0.0.1:1025` and GoodJob exposes its status
on port `7433` inside the devcontainer. The legacy CCD export Procfile only
starts an idle placeholder, so this launcher skips it.

After the first start, copy Caddy's public root certificate out of the
devcontainer and trust it for SSL on the host. On macOS, import it using
Keychain Access. The named Caddy volume keeps the same CA across rebuilds.
Run this command on the host from the repo root while the devcontainer is up.

```bash
docker compose -f .devcontainer/docker-compose.yml cp \
  app:/home/app/.local/share/caddy/pki/authorities/local/root.crt ./et-dev-caddy-root.crt
```

### Run directly on macOS

Start from the repository root with the Git submodules initialized. Have a
running PostgreSQL server and make `pg_isready`, `caddy`, `mailpit`, and `pdftk`
available on `PATH`.

With `mise` activated in your shell, install the pinned Ruby, Node.js, Corepack,
and Azurite versions.

```bash
mise trust
mise install
```

If you manage your toolchain another way, select Ruby **4.0.10** and Node.js
**24.18.1**, then install Corepack and Azurite with npm. Use a user-owned prefix
and put its `bin` directory first on `PATH` so it takes precedence over any
Corepack bundled with Node.js.

```bash
npm install --global --prefix "$HOME/.local" corepack@0.36.0 azurite@3.38.0
export PATH="$HOME/.local/bin:$PATH"
```

With either setup, Corepack selects Yarn from each app's `package.json`.
Install Foreman into the active Ruby once, then start the stack.

```bash
gem install foreman -v 0.87.2
bin/dev
```

The Mac defaults use PostgreSQL at `127.0.0.1` with your macOS username, and
Caddy serves `https://et1.localhost:3443` on loopback.

Use port `3443` on the `https://*.localhost` URLs when running the full-system
test suite against this native stack.

Set `DB_HOST` and `DB_USERNAME` if your database uses different settings. To
use fresh application databases on the same PostgreSQL server, set
`DB_NAME_PREFIX` before bootstrapping. Pass the same database settings to any
RubyMine debug configuration. On macOS, trust the local Caddy CA for browser
access. Its public certificate is under
`${XDG_DATA_HOME:-$HOME/.local/share}/caddy/pki/authorities/local/root.crt`.

### Try Portless with ET1

Run `bin/bootstrap` inside the devcontainer first if its dependencies and
database are new. For the Portless experiment, leave Caddy stopped and start
Portless inside the devcontainer.

```bash
portless proxy start --foreground --port 443 --unprivileged --https --skip-trust
```

In a second terminal, run `portless et1 bin/debug-web et1` to let Portless assign
the Puma port. To debug instead, set the RubyMine script arguments to
`et1 --portless`. The debug launcher chooses a free loopback port, registers
`et1.localhost`, and restores any previous static alias on normal shutdown. If Portless itself
launched the original ET1 process, stop it or switch it to a static alias first.

To reach Portless from the Mac, run this from the repository root on the Mac.

```bash
bin/portless-host "$(docker compose -f .devcontainer/docker-compose.yml ps -q app)"
```

With ET1 registered, open `https://et1.localhost:8443`. Trust the container's
Portless CA (`/home/app/.portless/ca.pem`) in the Mac trust store first. Press
Ctrl-C to stop the relay.

### Bring your own proxy

If you already run a local Caddy or Portless instance, you can configure a route
yourself and run the app on the matching port. For example, point
`et1.localhost` at `127.0.0.1:8081` in the proxy and use
`bin/debug-web et1 8081` to launch the replacement with the devcontainer's
existing app settings. To run the full Procfile with a separately managed proxy,
use `foreman start -d "$PWD" -e /dev/null -f .devcontainer/Procfile --formation all=1,caddy=0`
after bootstrap, and configure the routes using the table above. With Portless
you can register a static route with
`portless alias et1 8081`. The corresponding Caddyfile entry is:

```caddyfile
et1.localhost {
    reverse_proxy 127.0.0.1:8081
}
```

The proxy, app runtime, and backing services can also run directly on a
laptop. The commands above use the devcontainer to supply those dependencies.

### Running with Compose

The standalone Compose stack can be started with the `et_full_system` tool
or directly with `docker compose`.

To run in docker compose, please make sure that if you are using docker desktop that
it is not restricted too much.  The entire system needs 2GB of memory and at least 2 CPUs
but the more you can give it, the better.

All commands must be run in this directory - nowhere else !

### The ET Full System Method

If you are running for the first time or you have upgraded the et_full_system gem - do
```bash
et_full_system docker reset

```

Then, once this is done - run

```bash
et_full_system docker server
```

### The Docker Compose Method

First, ensure you have the following installed

- Docker Desktop (https://www.docker.com/products/docker-desktop)


Then, run the following command

```bash
docker compose up --build
```

you should see lots of logs flying by, but there is a message that will
display once it has finished and it looks like this

```bash
et-full-system-servers-finished-development-1       | ******************************************************************
et-full-system-servers-finished-development-1       | *                                                                *
et-full-system-servers-finished-development-1       | *         All services are now ready for use                     *
et-full-system-servers-finished-development-1       | *                                                                *
et-full-system-servers-finished-development-1       | ******************************************************************
et-full-system-servers-finished-development-1 exited with code 0


```

Note that after this, you will start to see '/health' requests which docker uses
for health checks, so if you weren't watching carefully, you might need to scroll up a bit.

#### Stopping

To stop the system, press CTRL-C in the terminal window where you ran the command.

#### Restarting

After the system has been run for the first time, the databases will be present,
the images will be built etc..  So restarting is much quicker.  To restart, simply
use the same command as for running the system.

If you are 100% sure that no files have changed since last time, you can omit the '--build'
from the command.  However, this adds very little time as docker caches the results of
previous builds anyway.

#### Resetting

If you have a need to restart but scrapping your databases and starting again, you can
use the following command

```bash
docker compose down -v
```

and then restart as normal.

If you need to go further and scrap the images as well, you can use

```bash
docker compose down -v --rmi all
```

and then restart as normal.

-------------------------------------------

## Local Kubernetes (OrbStack)

Services can be built and deployed individually from their own directories,
with an optional parent command for a selected set or all configured services.
ET1, API, ET3 and admin have local Kubernetes profiles, with shared PostgreSQL, Azurite and fake support services. See
[the Kubernetes instructions](kubernetes/README.md).
