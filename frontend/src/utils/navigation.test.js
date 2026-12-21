import test from 'node:test';
import assert from 'node:assert/strict';
import { readRoute, accountUrl } from './navigation.js';
import { tourRoutes } from '../data/tourRoutes.js';

const filters = {
    region: [{ value: 'peninsula' }],
    category: [{ value: 'history' }],
    theme: [{ value: 'heritage' }],
};

test('主页面、文创分类、首页锚点和主题路线均可直接打开', () => {
    for (const page of ['home', 'attractions', 'discovery', 'bookmarks', 'planner', 'guide']) {
        assert.equal(readRoute('#' + page, filters).page, page);
    }
    assert.equal(readRoute('#discovery/craft').kind, 'product');
    assert.equal(readRoute('#map-preview').anchor, 'map-preview');
    for (const tour of tourRoutes) {
        assert.equal(readRoute('#tour/' + tour.id).tour, tour);
    }
});

test('无效路线回首页，未知条件不会传给景点接口', () => {
    assert.equal(readRoute('#tour/unknown').page, 'home');
    assert.equal(readRoute('#unknown').page, 'home');
    const route = readRoute('#attractions?region=bad&theme=heritage&less_known=0&x=y', filters);
    assert.equal(route.params.toString(), 'theme=heritage');
});

test('登录及注册链接完整保留已提交的组合筛选和特殊字符', () => {
    const input = { q: '大三巴 & +#?', region: 'peninsula', category: 'history', theme: 'heritage', less_known: '1' };
    const hash = '#attractions?' + new URLSearchParams(input);
    for (const action of ['login', 'register']) {
        const link = new URL(accountUrl(action, hash), 'https://example.org');
        assert.equal(link.pathname, '/accounts/' + action + '/');
        assert.equal(link.searchParams.get('next'), '/' + hash);
        assert.deepEqual(Object.fromEntries(readRoute(hash, filters).params), input);
    }
});
