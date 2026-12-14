<script setup>
import { ref, computed, nextTick } from 'vue';
import HomeRail from './HomeRail.vue';
import TodayPanel from './TodayPanel.vue';
import { tourRoutes } from '../data/tourRoutes';

const props = defineProps({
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

const emit = defineEmits(['navigate', 'open-place', 'explore-theme', 'explore-region']);
const selectedTour = ref(null);
const tourDetail = ref(null);

async function openTour(tour) {
    selectedTour.value = tour;
    await nextTick();
    tourDetail.value?.focus({ preventScroll: true });
    window.scrollTo(0, 0);
}

async function closeTour() {
    const id = selectedTour.value.id;
    selectedTour.value = null;
    await nextTick();
    document.getElementById('home-walk-' + id)?.focus();
}

// 根据图片编号查找已有景点照片
function tourImage(tour) {
    const place = props.attractions.find(
        (item) => item.artwork === tour.photo || item.slug === tour.photo,
    );

    return place?.image_url || '';
}

// 根据 slug 查找路线中的景点
const routeStops = computed(() => {
    if (!selectedTour.value) return [];

    return selectedTour.value.stops.map((stop) => {
        const place = props.attractions.find((item) =>
            stop.slug ? item.slug === stop.slug : item.name === stop.name,
        );

        return {
            ...stop,
            place,
        };
    });
});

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
        const cover = matchedPlaces.find(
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

            return {
                ...item,
                count: places.length,
                image_url: featuredPlace?.image_url || '',
            };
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
                    <button type="button" @click="emit('navigate', 'attractions')">探索景点 →</button>
                    <a href="#home-regions">按地区探索 ↓</a>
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
                    @click="openTour(tour)"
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
                        <small>{{ item.count }} 个景点{{ item.image_url ? '' : ' · 暂无图片' }}</small>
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
    </section>

    <!-- 路线详情 -->
    <section v-else ref="tourDetail" tabindex="-1" class="page-section">
        <el-button @click="closeTour"> ← 返回首页 </el-button>

        <div class="hero">
            <p class="eyebrow">{{ selectedTour.area }} · {{ selectedTour.theme }}</p>

            <h1>{{ selectedTour.name }}</h1>

            <p>{{ selectedTour.description }}</p>

            <el-space wrap>
                <el-tag>{{ selectedTour.duration }}</el-tag>
                <el-tag>{{ selectedTour.stops.length }} 站</el-tag>
                <el-tag type="info">步行路线</el-tag>
            </el-space>
        </div>

        <el-card shadow="never">
            <template #header>
                <h2>沿途景点</h2>
            </template>

            <el-timeline>
                <el-timeline-item
                    v-for="(stop, index) in routeStops"
                    :key="index"
                    :timestamp="`第 ${index + 1} 站`"
                    placement="top"
                >
                    <h3>{{ stop.place?.name || stop.name }}</h3>

                    <p>{{ stop.note }}</p>

                    <p>
                        {{ stop.place?.address || stop.address }}
                    </p>

                    <p v-if="stop.place?.visit_minutes || stop.minutes">
                        建议停留：
                        {{ stop.place?.visit_minutes || stop.minutes }}
                        分钟
                    </p>

                    <el-button v-if="stop.place" @click="emit('open-place', stop.place)">
                        查看景点详情
                    </el-button>

                    <el-link
                        v-if="stop.mapQuery && !stop.place"
                        :href="
                            'https://www.google.com/maps/search/?api=1&query=' +
                            encodeURIComponent(stop.mapQuery)
                        "
                        target="_blank"
                        rel="noopener noreferrer"
                    >
                        查看地图
                    </el-link>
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
