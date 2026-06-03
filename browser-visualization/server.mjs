import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const root = fileURLToPath(new URL(".", import.meta.url));
const port = Number(process.env.PORT || 8090);

const contentTypes = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "text/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
};

function safePath(urlPath) {
  const rawPath = decodeURIComponent(urlPath.split("?")[0]);
  const cleanPath = normalize(rawPath).replace(/^[/\\]+/, "").replace(/^(\.\.[/\\])+/, "");
  if (cleanPath === "" || cleanPath === ".") {
    return join(root, "index.html");
  }
  return join(root, cleanPath);
}

createServer(async (request, response) => {
  try {
    const path = safePath(request.url || "/");
    const extension = extname(path);
    const file = await readFile(path);
    response.writeHead(200, {
      "Content-Type": contentTypes[extension] || "application/octet-stream",
      "Cache-Control": "no-store",
    });
    response.end(file);
  } catch (error) {
    if ((request.url || "").startsWith("/data/")) {
      response.writeHead(404, { "Content-Type": "application/json" });
      response.end(JSON.stringify({ error: "not found" }));
      return;
    }

    try {
      const file = await readFile(join(root, "index.html"));
      response.writeHead(200, { "Content-Type": contentTypes[".html"] });
      response.end(file);
    } catch {
      response.writeHead(500, { "Content-Type": "text/plain; charset=utf-8" });
      response.end(String(error));
    }
  }
}).listen(port, "127.0.0.1", () => {
  console.log(`Cosmo ML browser app: http://127.0.0.1:${port}`);
});
