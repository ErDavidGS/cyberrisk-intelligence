import {proxy} from '../server/proxy.mjs';

export default {fetch: request => proxy(request, '/health')};
