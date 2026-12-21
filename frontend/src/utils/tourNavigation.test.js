import assert from 'node:assert/strict';
import test from 'node:test';
import { tourRoutes } from '../data/tourRoutes.js';
import { resolveTourStops, walkingRouteUrl } from './tourNavigation.js';

test('四条路线按策划顺序生成起点、途经点和终点', () => {
    for (const tour of tourRoutes) {
        const catalogue = tour.stops.map(({ slug }, i) => ({ slug, lat: 22 + i / 100, lng: 113 }));
        const stops = resolveTourStops(tour.stops, [...catalogue].reverse());
        const query = new URL(walkingRouteUrl(stops)).searchParams;
        assert.equal(query.get('travelmode'), 'walking');
        assert.deepEqual([
            query.get('origin'),
            ...(query.get('waypoints')?.split('|') ?? []),
            query.get('destination'),
        ], catalogue.map((item) => `${item.lat},${item.lng}`));
        assert.ok(stops.every((stop) => new URL(stop.mapUrl).searchParams.get('travelmode') === 'walking'));
    }
});

test('路环缺少目录数据时保留原有名称查询和整条路线', () => {
    const tour = tourRoutes.find((item) => item.id === 'coloane-village');
    const stops = resolveTourStops(tour.stops, [{ slug: tour.stops.at(-1).slug, lat: 22, lng: 113 }]);
    const params = new URL(walkingRouteUrl(stops)).searchParams;
    assert.equal(params.get('origin'), '路环码头 澳门');
    assert.equal(params.get('waypoints'), '路环三圣宫 金花庙 澳门');
    assert.equal(new URL(stops[1].mapUrl).searchParams.get('query'), params.get('waypoints'));
    assert.equal(stops[1].located, false);
});

test('无有效坐标或明确查询时允许单站搜索，不跳过缺失的中间站', () => {
    const stops = resolveTourStops([
        { mapQuery: 'A' }, { name: 'B & C', slug: 'b' }, { mapQuery: 'D' },
    ], [{ slug: 'b', lat: null, lng: 113 }]);
    assert.equal(new URL(stops[1].mapUrl).searchParams.get('query'), 'B & C 澳门');
    assert.equal(walkingRouteUrl(stops), '');
    assert.equal(walkingRouteUrl(stops.slice(0, 1)), '');
});
