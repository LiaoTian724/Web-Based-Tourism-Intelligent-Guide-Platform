<script setup>
import { ref, onMounted } from 'vue';

// API 数据
const data = ref(null);

// 页面状态
const loading = ref(false);
const error = ref('');

// 格式化天气观测时间
const observationFormatter = new Intl.DateTimeFormat('zh-CN', {
    timeZone: 'Asia/Macau',
    month: '2-digit',
    day: '2-digit',
    hour: '2-digit',
    minute: '2-digit',
    hourCycle: 'h23',
});

function formatObservationTime(value) {
    if (!value) return '';
    const date = new Date(value);

    if (Number.isNaN(date.getTime())) {
        return '时间未知';
    }

    return observationFormatter.format(date);
}

// 请求 Django API
async function loadToday() {
    loading.value = true;
    error.value = '';

    try {
        const response = await fetch('/api/today/');

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        data.value = await response.json();
    } catch (err) {
        error.value = err.message || '获取今日出行数据失败';
        console.error('Today API error:', err);
    } finally {
        loading.value = false;
    }
}

// 组件挂载时获取数据
onMounted(loadToday);
</script>

<template>
    <section class="page-section">
        <!-- 标题 -->
        <div class="section-heading">
            <div>
                <p class="eyebrow">MACAO TODAY</p>
                <h2>澳门今日出行</h2>
            </div>

            <el-text v-if="data" type="info">
                {{ data.date }}
            </el-text>
        </div>

        <!-- API 错误 -->
        <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />

        <!-- 天气与客流 -->
        <el-row :gutter="20" class="card-row">
            <!-- 天气实况 -->
            <el-col :xs="24" :md="12">
                <el-card shadow="never" v-loading="loading">
                    <template #header>
                        <h3>天气实况</h3>
                    </template>

                    <template v-if="data?.weather?.observed_at">
                        <el-statistic
                            title="当前气温"
                            :value="Number(data.weather.temperature)"
                            :precision="1"
                            suffix="°C"
                        />

                        <el-space wrap class="section-gap">
                            <el-tag>
                                {{ data.weather.condition }}
                            </el-tag>

                            <el-tag type="info"> 湿度 {{ data.weather.humidity }}% </el-tag>
                        </el-space>

                        <p class="muted">
                            观测时间：
                            {{ formatObservationTime(data.weather.observed_at) }}
                        </p>
                    </template>

                    <el-empty
                        v-else-if="!loading"
                        description="暂时无法获取天气数据"
                        :image-size="70"
                    />

                    <el-link
                        href="https://data.gov.mo/Detail?id=070f7d9b-f734-4269-841c-0859912a5b15"
                        target="_blank"
                        type="primary"
                    >
                        天气数据来源 ↗
                    </el-link>
                </el-card>
            </el-col>

            <!-- 客流与口岸 -->
            <el-col :xs="24" :md="12">
                <el-card shadow="never">
                    <template #header>
                        <h3>客流与口岸</h3>
                    </template>

                    <p>出发前可以查看澳门景点客流预测， 以及各口岸的通关状态。</p>

                    <el-space wrap class="section-gap">
                        <el-link
                            href="https://poimonitor.macaotourism.gov.mo/"
                            target="_blank"
                            type="primary"
                        >
                            查看景点客流 ↗
                        </el-link>

                        <el-link
                            href="https://www.fsm.gov.mo/psp/pspmonitor"
                            target="_blank"
                            type="primary"
                        >
                            查看口岸状态 ↗
                        </el-link>
                    </el-space>
                </el-card>
            </el-col>
        </el-row>

        <!-- 近期活动 -->
        <el-card shadow="never" class="section-gap">
            <template #header>
                <h3>近期活动</h3>
            </template>

            <p class="muted">
                查看澳门近期节庆、展览、文化活动及体育赛事。 具体活动信息和日期以官方发布为准。
            </p>

            <el-link
                href="https://www.macaotourism.gov.mo/zh-hans/events"
                target="_blank"
                type="primary"
            >
                全部官方活动 ↗
            </el-link>
        </el-card>
    </section>
</template>
