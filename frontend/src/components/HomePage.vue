<script setup>
import { ref, computed } from 'vue';
import { tourRoutes } from '../data/tourRoutes';

const props = defineProps({
    attractions: {
        type: Array,
        default: () => [],
    },
});

const emit = defineEmits(['navigate', 'open-place']);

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
                            <el-tag type="info">
                                {{ tour.duration }}
                            </el-tag>
                        </el-space>

                        <h3>{{ tour.name }}</h3>

                        <p class="summary">
                            {{ tour.note }}
                        </p>

                        <el-button type="primary" @click="selectedTour = tour">
                            查看路线
                        </el-button>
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
