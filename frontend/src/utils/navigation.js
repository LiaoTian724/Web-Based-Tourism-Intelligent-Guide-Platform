import { tourRoutes } from '../data/tourRoutes.js';

const pages = ['home', 'attractions', 'discovery', 'bookmarks', 'planner', 'guide'];
const anchors = ['sight-topics', 'home-regions', 'map-preview', 'travel-tips'];

// 只接受已有页面、首页锚点和路线，避免无效地址落入其他业务页面。
export function readRoute(hash, filters) {
    const [path, search] = hash.slice(1).split('?', 2);
    const tour = tourRoutes.find((item) => path === 'tour/' + item.id);
    if (tour) return { page: 'home', tour };
    if (anchors.includes(path)) return { page: 'home', anchor: path };
    if (path === 'planner/ai') return { page: 'planner', ai: true };
    if (path === 'discovery/craft') return { page: 'discovery', kind: 'product' };
    if (path === 'discovery') return { page: path, kind: 'food' };
    if (path !== 'attractions') return { page: pages.includes(path) ? path : 'home' };

    const input = new URLSearchParams(search);
    const params = new URLSearchParams();
    const keyword = input.get('q')?.trim().slice(0, 120);
    if (keyword) params.set('q', keyword);
    for (const [key, options] of Object.entries(filters)) {
        const value = input.get(key);
        if (value && options.some((item) => item.value === value)) params.set(key, value);
    }
    if (input.get('less_known') === '1') params.set('less_known', '1');
    return { page: path, params };
}

// 将整个哈希作为一个 next 参数传递，保留筛选条件中的特殊字符。
export function accountUrl(action, hash) {
    return '/accounts/' + action + '/?next=' + encodeURIComponent('/' + hash);
}
