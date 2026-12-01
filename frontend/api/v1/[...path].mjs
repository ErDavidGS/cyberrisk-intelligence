import {proxy} from '../../server/proxy.mjs';

export default {
  fetch(request) {
    const {pathname} = new URL(request.url);
    if (!/^\/api\/v1(?:\/[a-zA-Z0-9_-]+)+$/.test(pathname)) return new Response(null, {status:404});
    return proxy(request, pathname);
  },
};
