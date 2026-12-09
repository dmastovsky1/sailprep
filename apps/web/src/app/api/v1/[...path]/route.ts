// Forwards the browser's /api/v1 calls to the API. This replaces a next.config rewrite, which
// Next bakes in at build time: a Docker image built without SAILPREP_API_URL pointed every
// call at localhost inside the web container, so place search always failed.
const FORWARDED = ["content-type", "x-sailor-key", "accept"];

async function proxy(req: Request, { params }: { params: Promise<{ path: string[] }> }) {
  const api = process.env.SAILPREP_API_URL ?? "http://localhost:8000";
  const { path } = await params;
  const url = new URL(req.url);
  const target = `${api}/api/v1/${path.map(encodeURIComponent).join("/")}${url.search}`;
  const headers = new Headers();
  for (const name of FORWARDED) {
    const value = req.headers.get(name);
    if (value) headers.set(name, value);
  }
  const hasBody = req.method !== "GET" && req.method !== "HEAD";
  try {
    const res = await fetch(target, {
      method: req.method,
      headers,
      body: hasBody ? await req.arrayBuffer() : undefined,
      cache: "no-store",
    });
    return new Response(res.body, {
      status: res.status,
      headers: { "content-type": res.headers.get("content-type") ?? "application/json" },
    });
  } catch {
    return Response.json({ detail: `Can't reach the Sailprep API at ${api}` }, { status: 502 });
  }
}

export const dynamic = "force-dynamic";
export { proxy as GET, proxy as POST, proxy as PUT, proxy as DELETE };
