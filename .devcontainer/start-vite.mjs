import { createRequire } from "node:module";
import { join } from "node:path";
import { pathToFileURL } from "node:url";

const appRequire = createRequire(join(process.cwd(), "package.json"));
const { createServer } = await import(pathToFileURL(appRequire.resolve("vite")).href);
const publicUrl = new URL(process.env.ROOT_URL);

// Vite still loads the app's own config. Only the browser's HMR endpoint changes.
const server = await createServer({
  mode: "development",
  server: { hmr: { protocol: "wss", clientPort: Number(publicUrl.port || 443) } },
});
await server.listen();
server.printUrls();
