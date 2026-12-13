<script setup>
import { ref, computed } from 'vue';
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

        // 查找第一个有图片的景点
        let imageUrl = '';
        for (const place of matchedPlaces) {
            if (place.image_url) {
                imageUrl = place.image_url;
                break;
            }
        }
        // 将当前主题的信息添加到结果中
        result.push({
            ...item,
            count: matchedPlaces.length,
            image_url: imageUrl,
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
    <section v-if="!selectedTour">
        <!-- 首页介绍 -->
        <section class="hero">
            <p class="eyebrow">MACAO · 澳门半岛 · 氹仔 · 路环</p>

            <h1>循着街巷，读懂澳门。</h1>

            <p>从历史城区的石阶到海边的庙宇， 发现属于你的澳门漫步。</p>

            <el-space wrap>
                <el-button type="primary" @click="emit('navigate', 'attractions')">
                    探索景点
                </el-button>

                <el-button @click="emit('navigate', 'planner')"> 规划行程 </el-button>
            </el-space>
        </section>

        <!-- 今日出行 -->
        <TodayPanel />

        <!-- 主题观光 -->
        <section class="page-section">
            <div class="section-heading">
                <div>
                    <p class="eyebrow">EXPLORE BY THEME</p>
                    <h2>主题观光</h2>
                </div>

                <el-text type="info"> 根据景点类型探索澳门 </el-text>
            </div>

            <el-row :gutter="20" class="card-row">
                <el-col v-for="item in themeCards" :key="item.value" :xs="24" :sm="12" :lg="8">
                    <el-card class="content-card" shadow="hover">
                        <el-image
                            v-if="item.image_url"
                            :src="item.image_url"
                            :alt="item.label"
                            fit="cover"
                            loading="lazy"
                            class="card-image"
                        />

                        <div v-else class="image-placeholder card-image">暂无图片</div>
                        <h3>{{ item.label }}</h3>
                        <p class="summary">{{ item.count }} 个相关景点</p>
                        <el-button type="primary" :disabled="item.count === 0" @click="emit('explore-theme', item.value)">
                            浏览景点
                        </el-button>
                    </el-card>
                </el-col>
            </el-row>
        </section>

        <!-- 区域探索 -->
        <section class="page-section">
            <div class="section-heading">
                <div>
                    <p class="eyebrow">EXPLORE BY AREA</p>
                    <h2>区域探索</h2>
                </div>

                <el-text type="info"> 探索澳门三个主要区域 </el-text>
            </div>

            <el-row :gutter="20" class="card-row">
                <el-col v-for="item in regionCards" :key="item.value" :xs="24" :sm="12" :lg="8">
                    <el-card class="content-card" shadow="hover">
                        <el-image
                            v-if="item.image_url"
                            :src="item.image_url"
                            :alt="item.label"
                            fit="cover"
                            loading="lazy"
                            class="card-image"
                        />

                        <div v-else class="image-placeholder card-image">暂无图片</div>
                        <h3>{{ item.label }}</h3>
                        <p class="summary">{{ item.description }}</p>
                        <el-text type="info" size="small"> {{ item.count }} 个景点 </el-text>

                        <el-button
                            type="primary"
                            :disabled="item.count === 0"
                            @click="emit('explore-region', item.value)"
                        >
                            浏览区域
                        </el-button>
                    </el-card>
                </el-col>
            </el-row>
        </section>

        <!-- 主题路线 -->
        <section class="page-section">
            <div class="section-heading">
                <div>
                    <p class="eyebrow">MACAO WALKS</p>
                    <h2>主题行程</h2>
                </div>
            </div>

            <el-row :gutter="20" class="card-row">
                <el-col v-for="tour in tourRoutes" :key="tour.id" :xs="24" :sm="12" :lg="6">
                    <el-card class="content-card" shadow="hover">
                        <el-image
                            v-if="tourImage(tour)"
                            :src="tourImage(tour)"
                            :alt="tour.name"
                            fit="cover"
                            class="card-image"
                        />

                        <el-space wrap>
                            <el-tag>{{ tour.area }}</el-tag>
                            <el-tag type="info">{{ tour.duration }}</el-tag>
                        </el-space>
                        <h3>{{ tour.name }}</h3>
                        <p class="summary">{{ tour.note }}</p>
                        <el-button type="primary" @click="selectedTour = tour">查看路线</el-button>
                    </el-card>
                </el-col>
            </el-row>
        </section>
    </section>

    <!-- 路线详情 -->
    <section v-else class="page-section">
        <el-button @click="selectedTour = null"> ← 返回首页 </el-button>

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
