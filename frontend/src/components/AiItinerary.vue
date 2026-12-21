<script setup>
import { computed, ref, watch } from 'vue';
import { needsVerification, useAiItinerary } from '../utils/aiItinerary.js';

const props = defineProps({
    active: Boolean,
    options: { type: Array, required: true },
    defaults: { type: Array, default: () => [] },
    loginUrl: { type: String, required: true },
    csrfToken: { type: Function, required: true },
});

const interests = ref(props.options.map((item) => item.value).filter((key) => props.defaults.includes(key)));
const budget = ref(180);
const preference = ref('');
const result = ref(null);
const { history, selected, reading, generating, historyError, error, expired, loadHistory, generate }
    = useAiItinerary(props.csrfToken);
const unverified = computed(() => selected.value && needsVerification(selected.value));

watch(() => props.active, (active) => {
    if (active && !history.value.length && !historyError.value) loadHistory();
}, { immediate: true });

function showDraft(item) {
    selected.value = item;
    error.value = '';
    result.value.focus({ preventScroll: true });
    result.value.scrollIntoView({ block: 'start' });
}
</script>

<template>
    <section v-if="expired" class="planner-config" role="alert">
        <h2>登录状态已失效</h2>
        <el-link :href="loginUrl" type="primary">重新登录后查看 AI 行程 →</el-link>
    </section>
    <template v-else>
        <div class="planner-layout">
            <section class="planner-config" aria-labelledby="ai-config">
                <p class="planner-kicker">01 / PREFERENCES</p>
                <h2 id="ai-config">设置 AI 行程</h2>
                <el-form label-position="top" :disabled="generating" @submit.prevent>
                    <el-form-item label="感兴趣的景点类型（可多选）">
                        <el-checkbox-group v-model="interests" class="planner-interests">
                            <el-checkbox v-for="item in options" :key="item.value" :value="item.value">
                                {{ item.label }}
                            </el-checkbox>
                        </el-checkbox-group>
                    </el-form-item>
                    <el-form-item label="可用时间（分钟）">
                        <el-input-number v-model="budget" :min="30" :max="480" :precision="0" :value-on-clear="180" />
                        <span class="planner-range">30–480 分钟</span>
                    </el-form-item>
                    <el-form-item label="额外偏好（选填）">
                        <el-input v-model="preference" type="textarea" :rows="3" maxlength="300" show-word-limit
                            placeholder="例如，想拍老街夜景，途中找个地方喝咖啡" />
                    </el-form-item>
                    <p class="planner-note">生成 2–4 站的步行草案，成功后自动保存。与 AI 导览共享每人 24 小时 12 次额度，生成失败也可能计次。</p>
                    <el-button type="primary" native-type="button" :loading="generating" :disabled="reading"
                        @click="generate(budget, interests, preference)">
                        {{ generating ? '正在生成草案' : '生成 AI 行程' }}
                    </el-button>
                </el-form>
                <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
            </section>
            <section ref="result" class="planner-result ai-result" tabindex="-1" aria-labelledby="ai-result"
                :aria-busy="generating || reading">
                <header class="planner-heading">
                    <div>
                        <p class="planner-kicker">02 / AI WALKING ROUTE</p>
                        <h2 id="ai-result">AI 行程草案</h2>
                    </div>
                    <div v-if="selected && !generating" class="planner-duration">
                        {{ unverified ? '已核算' : '预计总时间' }} <strong>{{ selected.estimated_minutes }}</strong> 分钟
                    </div>
                </header>
                <div v-if="generating || (reading && !selected)" class="planner-progress" role="status">
                    <el-skeleton :rows="4" animated />
                    <p>{{ generating ? '正在安排站点并核验路线…' : '正在读取历史草案…' }}</p>
                </div>
                <template v-else-if="selected">
                    <p class="planner-note ai-summary">
                        {{ new Date(selected.created_at).toLocaleString('zh-CN') }} · 预算 {{ selected.budget_minutes }} 分钟
                        <span v-if="selected.request"> · {{ selected.request }}</span>
                    </p>
                    <el-alert v-if="unverified" type="warning" :closable="false" show-icon
                        :title="selected.warning || '含待核验地点，未计入未知路段，实际时间可能超出预算。'" />
                    <ol class="planner-stops">
                        <li v-for="(stop, index) in selected.stops" :key="index" class="planner-stop">
                            <span class="planner-number" aria-hidden="true">{{ index + 1 }}</span>
                            <div>
                                <span v-if="!index" class="planner-start">行程起点</span>
                                <span v-else-if="stop.walk_minutes == null" class="planner-walk">步行时间待核验</span>
                                <span v-else class="planner-walk">预计步行 {{ stop.walk_minutes }} 分钟</span>
                                <h3>{{ stop.name }}
                                    <el-tag size="small" :type="stop.verified ? 'success' : 'warning'">
                                        {{ stop.verified ? '已匹配景点' : '待核验' }}
                                    </el-tag>
                                </h3>
                                <p v-if="stop.reason" class="planner-note">{{ stop.reason }}</p>
                                <el-link v-if="stop.map_url" :href="stop.map_url" type="primary" target="_blank"
                                    rel="noopener noreferrer">在地图中搜索 ↗</el-link>
                            </div>
                            <span class="planner-visit">建议停留 {{ stop.minutes }} 分钟</span>
                        </li>
                    </ol>
                    <p class="planner-note">AI 建议仅供参考。步行时间按直线距离估算，出发前请确认地点和开放时间。</p>
                    <div v-if="!unverified && selected.navigation_url" class="planner-actions">
                        <el-link :href="selected.navigation_url" type="primary" target="_blank"
                            rel="noopener noreferrer">在 Google Maps 中查看路线 ↗</el-link>
                    </div>
                </template>
                <div v-else class="planner-empty" role="status">
                    <h3>你想怎样漫步澳门？</h3>
                    <p>选好兴趣和时间，点击「生成 AI 行程」查看路线。</p>
                </div>
            </section>
        </div>
        <section class="planner-history" aria-labelledby="ai-history">
            <header class="planner-heading">
                <div>
                    <p class="planner-kicker">RECENT DRAFTS</p>
                    <h2 id="ai-history">最近的 AI 草案</h2>
                </div>
                <el-button v-if="!historyError" :loading="reading" :disabled="generating" @click="loadHistory">
                    刷新历史
                </el-button>
            </header>
            <el-alert v-if="historyError" :title="historyError" type="error" :closable="false" show-icon>
                <el-button :disabled="generating" @click="loadHistory">重新读取历史</el-button>
            </el-alert>
            <div v-if="history.length" class="planner-history-list">
                <article v-for="item in history" :key="item.id" class="planner-history-card">
                    <ol class="planner-sequence">
                        <li v-for="(stop, index) in item.stops" :key="index">
                            <span v-if="index" aria-hidden="true">→</span>
                            {{ stop.name }} <small v-if="!stop.verified">待核验</small>
                        </li>
                    </ol>
                    <span class="planner-visit">
                        {{ needsVerification(item) ? '已核算' : '预计' }} {{ item.estimated_minutes }} 分钟
                    </span>
                    <el-button text type="primary" :disabled="generating || reading" @click="showDraft(item)">
                        {{ selected?.id === item.id ? '当前草案' : '查看草案' }}
                    </el-button>
                </article>
            </div>
            <p v-else-if="!reading && !historyError" class="planner-history-empty">暂无草案，这里会显示最近 8 条成功生成的行程。</p>
        </section>
    </template>
</template>

<style scoped>
.ai-result {
    overflow-wrap: anywhere;
    scroll-margin-top: 90px;
}
.ai-result .ai-summary {
    margin-top: 12px;
}
</style>
