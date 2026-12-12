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

### In the RubyMine devcontainer

From the repository root inside the devcontainer, install dependencies and
prepare the application databases, then start the Procfile with Invoker.

```bash
bin/bootstrap
invoker start .devcontainer/Procfile
```

PostgreSQL must already be running. Run bootstrap again after a rebuild or
when dependencies or database setup change. To restart just the Procfile
processes, run Invoker again. Press Ctrl-C to stop them.

`bin/dev` is a shortcut for both phases. Its `stop` command waits for the
selected process to exit before returning, which is useful when swapping in
the debugger.

To debug ET1 while the stack is running, open a second terminal in the
devcontainer and run `bin/dev stop et1`. This frees ET1's web port and keeps
its worker and the other services running. Use `bin/dev status` to list the
processes.

Create a **Ruby** run/debug configuration for `bin/debug-web` with script
argument `et1`, the repository root as its working directory, and the
devcontainer's Ruby as its interpreter. Disable Bundler in that configuration
and turn off **Attach to sub-processes automatically while debugging** in the
Ruby debugger settings. The launcher loads the service's bundle and runs Puma in
the debugger process. Start it with **Debug**, then open `https://et1.localhost`.

When you finish debugging, stop the RubyMine run and use `bin/dev start et1`
to restore the normal web process. For another web app, pass its name. The
launcher reads the port from the Procfile.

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
