// Serves /grove.bin by streaming the pre-split parts in public/__grove/ back together,
// because Cloudflare static assets reject single files larger than 25 MiB.
export default {
  async fetch(request, env) {
    const url = new URL(request.url);
    if (url.pathname === "/grove.bin" && (request.method === "GET" || request.method === "HEAD")) {
      const parts = [];
      let i = 0;
      while (true) {
        const name = "/__grove/grove.bin." + String(i).padStart(2, "0");
        const res = await env.ASSETS.fetch(new Request(new URL(name, url.origin)));
        if (!res.ok) break;
        parts.push(res);
        i++;
      }
      if (!parts.length) return new Response("scene data missing", { status: 404 });
      let size = 0;
      for (const p of parts) size += Number(p.headers.get("content-length") || 0);
      const headers = {
        "content-type": "application/octet-stream",
        "content-length": String(size),
        "cache-control": "public, max-age=600",
      };
      if (request.method === "HEAD") {
        for (const p of parts) p.body && p.body.cancel();
        return new Response(null, { headers });
      }
      const { readable, writable } = new TransformStream();
      (async () => {
        try {
          for (const p of parts) await p.body.pipeTo(writable, { preventClose: true });
          await writable.close();
        } catch (e) {
          await writable.abort(e);
        }
      })();
      return new Response(readable, { headers });
    }
    // With html_handling "none", "/" is not mapped to index.html automatically.
    if (url.pathname === "/" || url.pathname === "/index.html") {
      return env.ASSETS.fetch(new Request(new URL("/index.html", url.origin), request));
    }
    return env.ASSETS.fetch(request);
  },
};
