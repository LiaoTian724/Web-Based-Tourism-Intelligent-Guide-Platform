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
    <section class="today-panel" aria-label="澳门今日出行">
        <header>
            <div>
                <p class="home-kicker">MACAO TODAY</p>
                <h2>澳门今日出行</h2>
            </div>
            <time v-if="data" :datetime="data.date">{{ data.date }}</time>
        </header>

        <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />

        <div class="today-pair">
            <article aria-live="polite">
                <h3>天气实况</h3>
                <template v-if="data?.weather?.observed_at">
                    <p class="today-temperature">
                        {{ Number(data.weather.temperature).toFixed(1) }}<span> °C</span>
                    </p>
                    <p>{{ data.weather.condition }} · 湿度 {{ data.weather.humidity }}%</p>
                    <small>观测时间 {{ formatObservationTime(data.weather.observed_at) }}</small>
                </template>
                <p v-else>{{ loading ? '正在读取官方观测…' : '暂时无法获取天气数据' }}</p>
            </article>
            <article>
                <h3>客流与口岸</h3>
                <p>出发前可查看旅游局的景点客流预测，以及治安警察局的口岸通关状态。</p>
                <a href="https://poimonitor.macaotourism.gov.mo/" target="_blank" rel="noopener noreferrer">
                    查看景点客流 ↗
                </a>
                <a href="https://www.fsm.gov.mo/psp/pspmonitor" target="_blank" rel="noopener noreferrer">
                    查看口岸状态 ↗
                </a>
            </article>
        </div>

        <div class="today-events">
            <h3>近期活动</h3>
            <a href="https://www.macaotourism.gov.mo/zh-hans/events" target="_blank" rel="noopener noreferrer">
                全部官方活动 ↗
            </a>
        </div>
        <p>查看澳门近期节庆、展览、文化活动及体育赛事。具体活动信息和日期以官方发布为准。</p>
    </section>
</template>
