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

### Run the full stack with Portless and Foreman

In the devcontainer, start the stack from the repository root.

```bash
bin/dev
```

PostgreSQL is supplied by the environment. To install dependencies and prepare
the databases separately, run `bin/bootstrap`. After that, restart just the
processes with `foreman start -d "$PWD" -e /dev/null -f .devcontainer/Procfile`
after the proxy and aliases are ready. Ctrl-C stops the application processes.
Portless and the static aliases stay available for the next run.

To use live reload for styling work, start the stack with `bin/dev --vite et1`
(or `et3`). It starts the selected app alongside its own Vite process, with a
port assigned for that session. The browser still uses the app's HTTPS URL.
Regular stack runs build assets on demand without looking for another project's
Vite server.

#### Debug a running app in RubyMine

1. Leave the normal stack running.
2. Create a **Ruby** configuration for `bin/debug-web` with script arguments
   `et1 --portless` and the repository root as its working directory. Use the same
   Ruby interpreter as the stack. Disable Bundler for the launcher and turn off
   **Attach to sub-processes automatically while debugging**.
3. Click **Debug** and open the same ET1 URL. Add `--vite` if you want live reload
   in the debug session.

The launcher switches the Portless alias to the debug process on a free port.
On normal shutdown it restores the original alias. Other
apps that call a service directly by port continue to reach the original server.

#### Devcontainer URLs

Rebuild the devcontainer to get the pinned upstream Portless build with
`--bind-all`, ahead of its npm release. `bin/dev` starts the container's
Portless proxy on HTTPS port 443 and registers the aliases below. Docker publishes
that port on the host loopback interface. Stop any native proxy using host port
443 before starting the devcontainer. Inside the devcontainer the same hostnames
resolve to loopback, and `bin/dev` installs the Portless CA in the container's
trust store. Use URLs such as `https://et1.localhost` in the browser and test suite.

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

After the first start, copy Portless's public root certificate out of the
devcontainer and trust it for SSL on the host. On macOS, import it using
Keychain Access. The named Portless volume keeps the same CA across rebuilds.
Run this command on the host from the repo root while the devcontainer is up.

```bash
docker compose -f .devcontainer/docker-compose.yml cp \
  app:/home/app/.portless/ca.pem ./et-dev-portless-root.crt
```

### Run directly on macOS

Start from the repository root with the Git submodules initialized. Have a
running PostgreSQL server and make `pg_isready`, `mailpit`, and `pdftk`
available on `PATH`.

With `mise` activated in your shell, install the pinned Ruby, Node.js, Corepack,
Azurite, and Portless versions.

```bash
mise trust
mise install
```

If you manage your toolchain another way, select Ruby **4.0.10** and Node.js
**24.18.1**, then install Corepack, Azurite, and Portless with npm. Use a user-owned prefix
and put its `bin` directory first on `PATH` so it takes precedence over any
Corepack bundled with Node.js.

```bash
npm install --global --prefix "$HOME/.local" corepack@0.36.0 azurite@3.38.0 portless@0.19.0
export PATH="$HOME/.local/bin:$PATH"
```

With either setup, Corepack selects Yarn from each app's `package.json`.
Install Foreman into the active Ruby with `gem install foreman -v 0.87.2`.

Start your own Portless proxy once if it is not already running on HTTPS port
443 with the `localhost` TLD. Portless may prompt for sudo to open the port and
trust its CA.

```bash
portless proxy start
```

Run `bin/dev` from the repository root. It registers the ET aliases with the
running proxy and starts the apps. The proxy remains under your control.
Use `https://et1.localhost` in the browser and test suite. If a Ruby client
cannot resolve the aliases, run `portless hosts sync` after registration.

The Mac defaults use PostgreSQL at `127.0.0.1` with your macOS username.
Set `DB_HOST` and `DB_USERNAME` if your database uses different settings. To
use fresh application databases on the same PostgreSQL server, set
`DB_NAME_PREFIX` before bootstrapping. Pass the same database settings to any
RubyMine debug configuration.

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
