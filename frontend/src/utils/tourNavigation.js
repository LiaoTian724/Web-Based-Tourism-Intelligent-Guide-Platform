// 优先使用已启用景点的坐标。没有目录记录时，仅使用策划路线明确提供的地图查询。
export function resolveTourStops(stops, attractions) {
    return stops.map((stop) => {
        const place = attractions.find((item) =>
            stop.slug ? item.slug === stop.slug : item.name === stop.name,
        );
        const located = Number.isFinite(place?.lat) && Math.abs(place.lat) <= 90
            && Number.isFinite(place?.lng) && Math.abs(place.lng) <= 180;
        const destination = located ? `${place.lat},${place.lng}` : stop.mapQuery;
        const query = stop.mapQuery || `${stop.name} 澳门`;
        const mapUrl = located
            ? place.navigation_url || 'https://www.google.com/maps/dir/?' + new URLSearchParams({
                api: '1', destination, travelmode: 'walking',
            })
            : 'https://www.google.com/maps/search/?' + new URLSearchParams({ api: '1', query });
        return { ...stop, place, located, destination, mapUrl };
    });
}

// 保持策划顺序，缺少任意站点时不拼接一条跳站的路线。
export function walkingRouteUrl(stops) {
    const points = stops.map((stop) => stop.destination);
    if (points.length < 2 || points.some((point) => !point)) return '';
    const params = new URLSearchParams({
        api: '1',
        origin: points[0],
        destination: points.at(-1),
        travelmode: 'walking',
    });
    if (points.length > 2) params.set('waypoints', points.slice(1, -1).join('|'));
    return 'https://www.google.com/maps/dir/?' + params;
}
