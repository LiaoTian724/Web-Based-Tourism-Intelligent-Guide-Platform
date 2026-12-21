<script setup>
import { ref, computed } from 'vue';
import AttractionMap from './AttractionMap.vue';
import HomeRail from './HomeRail.vue';
import TodayPanel from './TodayPanel.vue';
import { tourQuestion } from '../utils/guideDraft.js';
import { tourRoutes } from '../data/tourRoutes';
import { resolveTourStops, walkingRouteUrl } from '../utils/tourNavigation.js';

const props = defineProps({
    selectedTour: { type: Object, default: null },
    attractions: {
        type: Array,
        default: () => [],
    },
    themes: {
        type: Array,
        default: () => [],
    },
    regions: {
        type: Array,
        default: () => [],
    },
});

const emit = defineEmits(['ask-guide', 'navigate', 'open-place', 'explore-theme', 'explore-region']);
const selectedMapId = ref(null);
const mapRegion = ref('');
const mapPlaces = computed(() => mapRegion.value
    ? props.attractions.filter((place) => place.region === mapRegion.value)
    : props.attractions);

function changeMapRegion(region) {
    mapRegion.value = region;
    selectedMapId.value = null;
}

function openMapPlace(id) {
    const place = props.attractions.find((item) => item.id === id);
    if (!place) return;
    selectedMapId.value = id;
    emit('open-place', place);
}

const travelTips = [
    {
        title: '抵达澳门',
        description: '查看机场、客运码头和陆路抵达方式。',
        url: 'https://www.macaotourism.gov.mo/zh-hans/travelessential/before-you-travel/travelling-to-macao',
        icon: 'M22 12v2l-9-2v6l3 2v1l-4-1-4 1v-1l3-2v-6l-9 2v-2l9-5V4a1 1 0 0 1 2 0v3z',
    },
    {
        title: '市内交通',
        description: '查澳门巴士、轻轨和出租车资料。',
        url: 'https://www.macaotourism.gov.mo/zh-hans/travelessential/before-you-travel/local-transportation',
        icon: 'M4 16V6q0-3 3-3h10q3 0 3 3v10q0 3-3 3H7q-3 0-3-3ZM4 7h16M4 13h16M7 16h1m8 0h1M7 19v2m10-2v2',
    },
    {
        title: '旅客询问处',
        description: '查找口岸和机场的旅客服务点。',
        url: 'https://www.macaotourism.gov.mo/zh-hans/travelessential/useful-info/tourist-information',
        icon: 'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0ZM12 7v.5M10 11h2v6m-2 0h4',
    },
];

// 根据图片编号查找已有景点照片
function tourImage(tour) {
    const place = props.attractions.find(
        (item) => item.artwork === tour.photo || item.slug === tour.photo,
    );
    return place?.image_url || '';
}

const routeStops = computed(() =>
    resolveTourStops(props.selectedTour?.stops || [], props.attractions),
);
const routeUrl = computed(() => walkingRouteUrl(routeStops.value));

const topicPhotos = {
    heritage: 'senado',
    museums: 'taipa',
    churches: 'st-dominics-church',
    temples: 'ama',
    parks: 'lou-lim-ioc-garden',
    fortresses: 'mount-fortress',
    other: 'rua-do-cunha',
};

// 根据主题统计景点数量，并寻找对应展示图片
const themeCards = computed(() => {
    const result = [];

    // 遍历每一个主题
    for (const item of props.themes) {
        // 跳过没有 value 的主题
        if (!item.value) {
            continue;
        }

        // 保存属于当前主题的景点
        const matchedPlaces = [];

        // 遍历所有景点
        for (const place of props.attractions) {
            // 获取当前景点的主题列表
            const topics = place.sight_topics || [];

            // 检查景点是否属于当前主题
            for (const topic of topics) {
                if (topic.id === item.value) {
                    matchedPlaces.push(place);
                    break;
                }
            }
        }

        // 优先展示主题代表照片，缺图时使用该主题下的其他照片
        const photo = topicPhotos[item.value];
        const cover =
            matchedPlaces.find(
                (place) => place.image_url && (place.artwork === photo || place.slug === photo),
            ) || matchedPlaces.find((place) => place.image_url);

        // 将当前主题的信息添加到结果中
        result.push({
            ...item,
            count: matchedPlaces.length,
            image_url: cover?.image_url || '',
        });
    }
    return result;
});

// 根据区域统计景点数量，并寻找代表图片
const regionCards = computed(() =>
    props.regions
        .filter((item) => item.value)
        .map((item) => {
            const places = props.attractions.filter((place) => place.region === item.value);
            const featuredPlace = places.find((place) => place.image_url);

            return { ...item, count: places.length, image_url: featuredPlace?.image_url || '' };
        }),
);
</script>

<template>
    <section v-if="!selectedTour" class="home-page">
        <section class="home-hero">
            <div class="home-intro">
                <p class="home-kicker">MACAO · 澳门半岛 · 氹仔 · 路环</p>
                <h1>循着街巷，<br />读懂澳门。</h1>
                <p>从历史城区的石阶到海边的庙宇，找到下一站，安排一段自己的城市漫步。</p>
                <div class="home-actions">
                    <a href="#sight-topics">按主题探索 ↓</a>
                    <el-button @click="emit('navigate', 'planner')">规划步行行程 →</el-button>
                    <div class="home-shortcuts">
                        <button type="button" @click="emit('navigate', 'attractions')">
                            探索景点 →
                        </button>
                        <a href="#home-regions">按地区探索 ↓</a>
                        <a href="#map-preview">看澳门地图 ↓</a>
                        <a href="#travel-tips">行前实用信息 ↓</a>
                    </div>
                </div>
            </div>
            <TodayPanel />
        </section>

        <section class="home-section" aria-labelledby="walks-title">
            <header>
                <p class="home-kicker">01 / MACAO WALKS</p>
                <h2 id="walks-title">主题行程</h2>
                <p>四条步行路线，沿着街巷认识不同的澳门。</p>
            </header>
            <HomeRail label="主题行程" class="home-walks">
                <button
                    v-for="tour in tourRoutes"
                    :key="tour.id"
                    :id="'home-walk-' + tour.id"
                    type="button"
                    class="home-photo home-walk"
                    @click="emit('navigate', 'tour/' + tour.id)"
                >
                    <img v-if="tourImage(tour)" :src="tourImage(tour)" alt="" loading="lazy" />
                    <span>
                        <small>{{ tour.area }} · {{ tour.duration }}</small>
                        <strong>{{ tour.name }} <span aria-hidden="true">→</span></strong>
                        {{ tour.note }}
                    </span>
                </button>
            </HomeRail>
        </section>

        <section id="sight-topics" class="home-section" aria-labelledby="topics-title">
            <header>
                <p class="home-kicker">02 / SIGHTSEEING</p>
                <h2 id="topics-title">按主题观光</h2>
                <p>按兴趣选主题，再按地区查找。同一景点可以属于多个主题。</p>
            </header>
            <HomeRail label="观光主题" class="home-topics">
                <button
                    v-for="item in themeCards"
                    :key="item.value"
                    type="button"
                    class="home-photo home-topic"
                    :disabled="!item.count"
                    @click="emit('explore-theme', item.value)"
                >
                    <img v-if="item.image_url" :src="item.image_url" alt="" loading="lazy" />
                    <span>
                        <strong>{{ item.label }}</strong>
                        <small
                            >{{ item.count }} 个景点{{ item.image_url ? '' : ' · 暂无图片' }}</small
                        >
                    </span>
                </button>
            </HomeRail>

            <div id="home-regions" role="group" aria-label="按地区观光">
                <strong>按地区</strong>
                <button
                    v-for="item in regionCards"
                    :key="item.value"
                    type="button"
                    :disabled="!item.count"
                    @click="emit('explore-region', item.value)"
                >
                    <img v-if="item.image_url" :src="item.image_url" alt="" loading="lazy" />
                    <span>
                        <strong>{{ item.label }}</strong> · {{ item.count }} 个景点
                        {{ item.image_url ? '' : ' · 暂无图片' }}
                        <small>{{ item.description }}</small>
                    </span>
                </button>
            </div>
        </section>

        <section
            id="map-preview"
            class="home-section home-map-preview"
            aria-labelledby="home-map-title"
        >
            <header>
                <div>
                    <p class="home-kicker">03 / MACAO MAP</p>
                    <h2 id="home-map-title">澳门景点地图</h2>
                    <p>点击带“处”的标记放大，选择景点查看详情或导航。</p>
                </div>
                <el-button @click="emit('navigate', mapRegion ? 'attractions?region=' + mapRegion : 'attractions')">
                    进入景点探索 →
                </el-button>
            </header>
            <AttractionMap
                :places="mapPlaces"
                :regions="regions"
                :region="mapRegion"
                @change-region="changeMapRegion"
                :selected-id="selectedMapId"
                @select="openMapPlace"
            />
        </section>

        <section
            id="travel-tips"
            class="home-section home-travel-tips"
            aria-labelledby="home-tips-title"
        >
            <header>
                <p class="home-kicker">04 / TRAVEL ESSENTIALS</p>
                <h2 id="home-tips-title">行前实用信息</h2>
                <p>把抵达方式、当地交通和游客服务放在一起。</p>
            </header>
            <HomeRail label="行前实用信息">
                <a
                    v-for="tip in travelTips"
                    :key="tip.url"
                    class="home-travel-tip"
                    :href="tip.url"
                    target="_blank"
                    rel="noopener noreferrer"
                >
                    <svg viewBox="0 0 24 24" aria-hidden="true">
                        <path :d="tip.icon" />
                    </svg>
                    <span>
                        <strong>{{ tip.title }}</strong>
                        <small>{{ tip.description }}</small>
                    </span>
                    <span aria-hidden="true">↗</span>
                </a>
            </HomeRail>
        </section>
    </section>

    <!-- 路线详情 -->
    <section v-else class="page-section">
        <el-button @click="emit('navigate', 'home')"> ← 返回首页 </el-button>

        <div class="hero">
            <p class="eyebrow">{{ selectedTour.area }} · {{ selectedTour.theme }}</p>
            <h1>{{ selectedTour.name }}</h1>
            <p>{{ selectedTour.description }}</p>
            <el-space wrap>
                <el-tag>{{ selectedTour.duration }}</el-tag>
                <el-tag>{{ selectedTour.stops.length }} 站</el-tag>
                <el-tag type="info">步行路线</el-tag>
                <el-button
                    v-if="routeUrl"
                    tag="a"
                    type="primary"
                    :href="routeUrl"
                    target="_blank"
                    rel="noopener noreferrer"
                >整条路线步行导航 ↗</el-button>
                <el-button @click="emit('ask-guide', tourQuestion(selectedTour, routeStops))">
                    问 AI 导览
                </el-button>
            </el-space>
        </div>

        <el-card shadow="never">
            <template #header>
                <h2>沿途景点</h2>
            </template>

            <p v-if="!routeUrl" role="status">部分站点资料暂不可用，请逐站查看地图。</p>
            <p v-else-if="routeStops.some(stop => !stop.located)">
                部分站点按名称定位，出发前请在 Google Maps 确认位置。
            </p>
            <el-timeline>
                <el-timeline-item
                    v-for="(stop, index) in routeStops"
                    :key="index"
                    :timestamp="`第 ${index + 1} 站`"
                    placement="top"
                >
                    <h3>{{ stop.place?.name || stop.name }}</h3>
                    <p>{{ stop.note }}</p>
                    <p>{{ stop.place?.address || stop.address }}</p>
                    <p v-if="stop.place?.visit_minutes || stop.minutes">
                        建议停留：{{ stop.place?.visit_minutes || stop.minutes }}分钟
                    </p>

                    <el-space wrap>
                        <el-button v-if="stop.place" @click="emit('open-place', stop.place)">
                            查看景点详情
                        </el-button>
                        <el-link
                            :href="stop.mapUrl"
                            type="primary"
                            target="_blank"
                            rel="noopener noreferrer"
                        >{{ stop.located ? '步行导航' : '按名称搜索地图（待确认）' }} ↗</el-link>
                    </el-space>
                </el-timeline-item>
            </el-timeline>

            <el-alert
                title="出发前"
                :description="selectedTour.tip"
                type="info"
                :closable="false"
            />
        </el-card>
    </section>
</template>
