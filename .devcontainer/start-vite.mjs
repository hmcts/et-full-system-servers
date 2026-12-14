import { createRequire } from "node:module";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const appRequire = createRequire(join(process.cwd(), "package.json"));
const { createServer } = await import(pathToFileURL(appRequire.resolve("vite")).href);
const publicUrl = new URL(process.env.ROOT_URL);

// Portless sends this hostname to Vite, which forwards app requests to Puma.
const server = await createServer({
  mode: "development",
  server: {
    allowedHosts: [publicUrl.hostname],
    hmr: { protocol: "wss", clientPort: 443 },
    proxy: { "^/(?!vite-dev(?:/|$))": `http://127.0.0.1:${process.argv[2]}` },
  },
});
await server.listen();
server.printUrls();
