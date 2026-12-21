<script setup>
import { onMounted, onBeforeUnmount, ref, watch } from 'vue';
import localMap from '../assets/macau-map.svg?inline';
import L from 'leaflet';
import 'leaflet/dist/leaflet.css';

const props = defineProps({
    regions: { type: Array, required: true },
    region: { type: String, default: '' },
    places: { type: Array, default: () => [] },
    selectedId: { type: Number, default: null },
});

const emit = defineEmits(['select', 'change-region']);
const mapElement = ref(null);

const localBounds = [[22.099, 113.474], [22.227, 113.644]];
const tileState = ref('loading');
const failedTiles = new Set();
let tiles;
let timer;
let resizeObserver;
let map = null;
let markerLayer = null;
let points = [];

// 创建景点弹窗
function createPopup(place) {
    const box = document.createElement('div');

    const name = document.createElement('strong');
    name.textContent = place.name;

    const address = document.createElement('p');
    address.textContent = place.address;

    box.append(name, address);
    return box;
}

// 缩放后按屏幕距离合并相邻标记，选中的地点始终单独显示。
function drawMarkers() {
    markerLayer.clearLayers();
    const groups = [];
    for (const point of points) {
        const pixel = map.project(point.coords);
        const selected = point.place.id === props.selectedId;
        const near = !selected && map.getZoom() < map.getMaxZoom()
            && groups.find((group) => !group.selected && group.pixel.distanceTo(pixel) < 42);
        if (near) near.count++;
        else groups.push({ ...point, pixel, selected, count: 1 });
    }

    for (const { coords, place, number, selected, count } of groups) {
        const cluster = count > 1;
        const title = cluster ? `放大查看附近 ${count} 个景点` : place.name;
        const marker = L.marker(coords, {
            title,
            zIndexOffset: selected ? 1000 : 0,
            icon: L.divIcon({
                className: cluster ? 'attraction-pin map-cluster' : 'attraction-pin',
                html: `<span>${cluster ? count + '处' : number}</span>`,
                iconSize: [32, 32],
                iconAnchor: [16, 16],
            }),
        }).addTo(markerLayer);
        marker.getElement().setAttribute('aria-label', title);
        marker.on('click', () => {
            if (cluster) map.setView(coords, map.getZoom() + 2, { animate: false });
            else emit('select', place.id);
        });
        if (selected) marker.bindPopup(createPopup(place), { autoPan: false }).openPopup();
    }
}

// 缩放与自动定位均不保留异步动画，允许导航时立即卸载地图。
function focusSelected() {
    if (!map) return;
    const selected = points.find(({ place }) => place.id === props.selectedId);
    if (selected) {
        map.setView(selected.coords, Math.max(map.getZoom(), 16), { animate: false });
    }
    drawMarkers();
}

function renderMarkers() {
    if (!map) return;
    points = props.places.flatMap((place, index) => {
        const { lat, lng } = place;
        if (!Number.isFinite(lat) || !Number.isFinite(lng) || Math.abs(lat) > 90 || Math.abs(lng) > 180) {
            return [];
        }
        return [{ place, coords: [lat, lng], number: index + 1 }];
    });
    if (points.length) {
        map.fitBounds(points.map((point) => point.coords), { padding: [30, 30], maxZoom: 15, animate: false });
    } else {
        map.setView([22.17, 113.55], 12, { animate: false });
    }
    focusSelected();
}

// 本地街道图始终铺在瓦片下方，局部请求失败时也能看清道路。
function addBasemap() {
    map.createPane('localMap').style.zIndex = '190';
    L.imageOverlay(localMap, localBounds, { pane: 'localMap' }).addTo(map);
    tiles = L.tileLayer('https://tile.openstreetmap.org/{z}/{x}/{y}.png', {
        maxZoom: 19,
        bounds: localBounds,
        attribution: '<a href="https://www.openstreetmap.org/copyright">© OpenStreetMap contributors</a>',
    });
    tiles.on({
        loading() {
            clearTimeout(timer);
            timer = setTimeout(() => { tileState.value = 'slow'; }, 8000);
        },
        tileerror({ tile }) {
            tile.style.display = 'none';
            failedTiles.add(tile);
            tileState.value = 'failed';
        },
        tileunload({ tile }) {
            if (failedTiles.delete(tile) && !failedTiles.size && !tiles.isLoading()) {
                tileState.value = 'ready';
            }
        },
        load() {
            clearTimeout(timer);
            tileState.value = failedTiles.size ? 'failed' : 'ready';
        },
    });
    tiles.addTo(map);
}

function retryMap() {
    if (!map) {
        initMap();
        return;
    }
    failedTiles.clear();
    tileState.value = 'loading';
    tiles.redraw();
}

function disposeMap() {
    clearTimeout(timer);
    resizeObserver?.disconnect();
    map?.off('zoomend', drawMarkers);
    map?.remove();
    tiles?.off();
    points = [];
    failedTiles.clear();
    markerLayer = null;
    map = null;
}

function initMap() {
    tileState.value = 'loading';
    try {
        map = L.map(mapElement.value, {
            scrollWheelZoom: false,
            zoomAnimation: false,
            minZoom: 11,
            maxZoom: 19,
        });
        markerLayer = L.layerGroup().addTo(map);
        renderMarkers();
        addBasemap();
        map.on('zoomend', drawMarkers);
        resizeObserver = new ResizeObserver(() => map?.invalidateSize({ pan: false }));
        resizeObserver.observe(mapElement.value);
    } catch (error) {
        disposeMap();
        tileState.value = 'unavailable';
        console.error('地图初始化失败', error);
    }
}

onMounted(initMap);

// 景点数据发生变化时更新标记
watch(() => props.places, renderMarkers);

// 选中景点发生变化时定位
watch(() => props.selectedId, focusSelected);

onBeforeUnmount(disposeMap);
</script>

<template>
    <el-card shadow="never">
        <div class="map-tools">
            <div class="map-regions" role="group" aria-label="地图地区">
                <button
                    v-for="item in regions"
                    :key="item.value"
                    type="button"
                    :aria-pressed="region === item.value"
                    @click="emit('change-region', item.value)"
                >{{ item.value ? item.label : '全澳门' }}</button>
            </div>
            <el-select
                :model-value="selectedId"
                filterable
                aria-label="选择景点"
                :placeholder="places.length ? '搜索或选择景点' : '当前范围内没有景点'"
                :disabled="!places.length"
                @change="emit('select', $event)"
            >
                <el-option
                    v-for="place in places"
                    :key="place.id"
                    :value="place.id"
                    :label="place.name"
                />
            </el-select>
        </div>
        <div ref="mapElement" class="map-canvas" role="group" aria-label="澳门景点地图"></div>
        <div v-if="tileState !== 'ready'" class="map-status" role="status">
            <span v-if="tileState === 'unavailable'">地图暂不可用，仍可从上方选择景点。</span>
            <span v-else-if="tileState === 'loading'">正在加载在线地图…</span>
            <span v-else>在线地图{{ tileState === 'slow' ? '加载较慢' : '未完整加载' }}，已用本地街道图补充。</span>
            <el-button v-if="tileState !== 'loading'" link type="primary" @click="retryMap">重试</el-button>
        </div>
        <p class="muted">点击带“处”的标记放大，也可以从景点卡片定位。</p>
    </el-card>
</template>

<style scoped>
.map-canvas {
    background: #dcebed;
}
.map-canvas :deep(.map-cluster span) {
    background: var(--teal);
    color: #ffdd93;
    font-size: 11px;
    box-shadow: 0 0 0 4px #14604e30;
}
.map-tools, .map-status {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 8px 14px;
    padding: 12px 14px;
}
.map-regions {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
}
.map-regions button {
    padding: 6px 9px;
    border: 0;
    border-radius: 8px;
    background: transparent;
    color: var(--green);
    cursor: pointer;
    font: inherit;
    font-size: .82rem;
    font-weight: 650;
}
.map-regions button:hover {
    background: var(--el-color-primary-light-9);
}
.map-regions button[aria-pressed="true"] {
    background: var(--green);
    color: white;
}
.map-tools .el-select {
    flex: 1 1 190px;
    min-width: 0;
    max-width: 100%;
}
.map-status {
    background: var(--paper);
    color: var(--muted);
    font-size: .82rem;
}
</style>
