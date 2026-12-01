export async function proxy(request, pathname) {
  const configured = process.env.CYBERRISK_BACKEND_ORIGIN;
  if (!configured) return Response.json({detail: 'Backend unavailable'}, {status: 503});
  let target;
  try {target = new URL(configured)} catch {return Response.json({detail:'Backend unavailable'}, {status:503})}
  if (target.protocol !== 'https:' || target.username || target.password || target.pathname !== '/' || target.search || target.hash) {
    return Response.json({detail: 'Backend unavailable'}, {status: 503});
  }
  const incoming = new URL(request.url);
  target.pathname = pathname;
  target.search = incoming.search;

  const headers = new Headers();
  for (const name of ['accept', 'authorization', 'content-type', 'cookie', 'origin']) {
    const value = request.headers.get(name);
    if (value) headers.set(name, value);
  }
  try {
    const body = request.body ? await request.arrayBuffer() : undefined;
    const upstream = await fetch(target, {method:request.method, headers, body, redirect:'manual', signal:AbortSignal.timeout(50_000)});
    if (upstream.status >= 300 && upstream.status < 400) return Response.json({detail:'Bad gateway'}, {status:502});
    const responseHeaders = new Headers({'Cache-Control':'no-store'});
    for (const name of ['content-type', 'content-disposition', 'x-request-id', 'retry-after']) {
      const value = upstream.headers.get(name);
      if (value) responseHeaders.set(name, value);
    }
    for (const cookie of upstream.headers.getSetCookie()) responseHeaders.append('set-cookie', cookie);
    return new Response(upstream.body, {status:upstream.status, headers:responseHeaders});
  } catch {
    return Response.json({detail:'Backend unavailable'}, {status:503});
  }
}
