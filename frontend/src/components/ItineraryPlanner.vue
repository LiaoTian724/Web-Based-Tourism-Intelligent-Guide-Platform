<script setup>
import { computed, ref, watch } from 'vue';
import AiItinerary from './AiItinerary.vue';
import { itineraryQuestion } from '../utils/guideDraft.js';

const emit = defineEmits(['ask-guide']);
const props = defineProps({
    aiMode: Boolean,
    loginUrl: { type: String, required: true },
    categories: { type: Array, required: true },
    account: { type: Object, default: null },
});

// 从 App.vue 传入的分类中排除“全部分类”
const interestOptions = computed(() => props.categories.filter((item) => item.value));

const interests = ref([]);
const budgetMinutes = ref(180);

// 页面状态
const loading = ref(false);
const error = ref('');
const message = ref('');
const trip = ref(null);

const savedTrips = ref([]);
const savedError = ref('');

function getCsrfToken() {
    const cookie = document.cookie.split('; ').find((item) => item.startsWith('csrftoken='));
    return cookie ? decodeURIComponent(cookie.split('=')[1]) : '';
}

// 获取历史行程   GET
async function loadSavedTrips() {
    savedError.value = '';
    try {
        const response = await fetch('/api/itineraries/', {
            method: 'GET',
            credentials: 'same-origin',
        });
        const data = await response.json().catch(() => null);

        if (!response.ok) {
            throw new Error(data?.error || '获取历史行程失败');
        }
        savedTrips.value = data.items || [];
    } catch (err) {
        savedError.value = err.message;
    }
}

// 站点、导航地址和私人历史只从服务端获取。标签页内只存输入和恢复所需的标识。
const draftKey = 'macau.rule-plan.v1';
let edited = false;

function rememberDraft() {
    if (!props.account) return;
    try {
        sessionStorage.setItem(draftKey, JSON.stringify({
            owner: props.account.user_id ?? null,
            interests: interests.value,
            budget: budgetMinutes.value,
            generated: Boolean(trip.value),
            savedId: trip.value?.id ?? null,
        }));
    } catch {
        // 浏览器禁止存储时，切页仍由 KeepAlive 保留当前行程。
    }
}

function readDraft(account) {
    try {
        const draft = JSON.parse(sessionStorage.getItem(draftKey));
        if (!draft) return null;
        if (draft.owner !== null && draft.owner !== account.user_id) {
            sessionStorage.removeItem(draftKey);
            return null;
        }
        if (!Number.isInteger(draft.budget) || draft.budget < 30 || draft.budget > 480
            || !Array.isArray(draft.interests)) return null;
        return draft;
    } catch {
        return null;
    }
}

// 偏好改变后要求重新生成，避免用新预算保存旧路线。
function changePreferences() {
    edited = true;
    trip.value = null;
    message.value = '';
    error.value = '';
    rememberDraft();
}

// 直接打开 AI 页面时，等首次进入规则页再恢复规则预览，避免后台重新规划。
let restoredAccount = null;
watch([() => props.account, () => props.aiMode], async ([account, aiMode]) => {
    if (!account || aiMode || account === restoredAccount) return;
    restoredAccount = account;
    const history = account.authenticated ? loadSavedTrips() : null;
    // 异步取得账户时，不覆盖用户已编辑的表单或正在生成的预览。
    if (edited || loading.value || trip.value) {
        rememberDraft();
        return;
    }
    const draft = readDraft(account);
    const requested = draft?.interests ?? account.planner_interests ?? [];
    interests.value = interestOptions.value.map((item) => item.value)
        .filter((key) => requested.includes(key));
    if (!draft) return;
    budgetMinutes.value = draft.budget;
    if (draft.savedId) {
        await history;
        if (!edited && !loading.value && !trip.value) {
            trip.value = savedTrips.value.find((item) => item.id === draft.savedId) ?? null;
        }
    } else if (draft.generated) {
        // 登录返回或刷新时重新核算公开目录，不会自动保存。
        await generatePlan(false);
    } else {
        rememberDraft();
    }
}, { immediate: true });

// 生成或保存行程   POST
async function generatePlan(save = false) {
    if (loading.value) return;
    if (
        !Number.isInteger(budgetMinutes.value) ||
        budgetMinutes.value < 30 ||
        budgetMinutes.value > 480
    ) {
        error.value = '可用时间需要是 30 至 480 之间的整数';
        return;
    }

    if (save && !props.account?.authenticated) {
        error.value = '请登录后保存行程';
        return;
    }
    if (save && !trip.value?.stops.length) {
        return;
    }

    loading.value = true;
    error.value = '';
    message.value = '';
    if (!save) {
        trip.value = null;
    }

    try {
        let csrfToken = getCsrfToken();
        if (!csrfToken) {
            await fetch('/api/account/');
            csrfToken = getCsrfToken();
        }
        if (!csrfToken) {
            throw new Error('无法获取 CSRF Token');
        }

        const payload = {
            interests: interests.value,
            budget_minutes: Number(budgetMinutes.value),
            save: save,
        };
        if (save) {
            payload.stop_ids = trip.value.stops.map((stop) => stop.id); // 动态添加 stop_ids 属性
        }

        const response = await fetch('/api/itineraries/plan/', {
            method: 'POST',
            credentials: 'same-origin',
            headers: { 'Content-Type': 'application/json', 'X-CSRFToken': csrfToken },
            body: JSON.stringify(payload),
        });

        const data = await response.json().catch(() => null);
        if (!response.ok) {
            throw new Error(data?.error || '请求失败');
        }

        trip.value = data;
        rememberDraft();

        if (save && data.id) {
            message.value = '行程已保存';
            await loadSavedTrips();
        }
    } catch (err) {
        error.value = err.message || '生成行程失败';
    } finally {
        loading.value = false;
    }
}
</script>

<template>
    <section class="planner-page">
        <nav class="planner-modes" aria-label="行程规划方式">
            <a href="#planner" :aria-current="!aiMode ? 'page' : null">规则行程</a>
            <a href="#planner/ai" :aria-current="aiMode ? 'page' : null">AI 行程</a>
        </nav>
        <div v-show="aiMode">
            <AiItinerary
                v-if="account?.authenticated"
                :key="account.user_id"
                :active="aiMode"
                :options="interestOptions"
                :defaults="account.planner_interests"
                :login-url="loginUrl"
                :csrf-token="getCsrfToken"
            />
            <section v-else class="planner-config">
                <p class="planner-kicker">AI WALKING ROUTE</p>
                <h2>让 AI 按你的偏好安排路线</h2>
                <p class="planner-note">登录后可生成 2–4 站的步行草案，并查看最近 8 条记录。与 AI 导览共享额度。</p>
                <el-link :href="loginUrl" type="primary">登录后使用 AI 行程 →</el-link>
            </section>
        </div>
        <div v-show="!aiMode" class="planner-layout">
            <section class="planner-config" aria-labelledby="planner-config-title">
                <p class="planner-kicker">01 / PREFERENCES</p>
                <h2 id="planner-config-title">设置你的行程</h2>
                <el-form
                    label-position="top"
                    :disabled="loading"
                    @submit.prevent="generatePlan(false)"
                >
                    <el-form-item label="感兴趣的景点类型（可多选）">
                        <el-checkbox-group v-model="interests" class="planner-interests" @change="changePreferences">
                            <el-checkbox
                                v-for="item in interestOptions"
                                :key="item.value"
                                :value="item.value"
                            >
                                {{ item.label }}
                            </el-checkbox>
                        </el-checkbox-group>
                    </el-form-item>
                    <el-form-item label="可用时间（分钟）">
                        <el-input-number
                            v-model="budgetMinutes"
                            :min="30"
                            :max="480"
                            :precision="0"
                            :value-on-clear="180"
                            @change="changePreferences"
                        />
                        <span class="planner-range">30–480 分钟</span>
                    </el-form-item>
                    <p class="planner-note">根据兴趣、停留时间和预计步行时间，最多安排四个景点。</p>
                    <el-button type="primary" native-type="submit" :loading="loading && !trip">
                        {{ loading && !trip ? '正在生成行程' : '生成行程' }}
                    </el-button>
                </el-form>
            </section>

            <section class="planner-result" aria-labelledby="planner-result-title" :aria-busy="loading">
                <header class="planner-heading">
                    <div>
                        <p class="planner-kicker">02 / WALKING ROUTE</p>
                        <h2 id="planner-result-title">行程建议</h2>
                    </div>
                    <div v-if="!error && trip?.stops.length" class="planner-duration">
                        预计总时间 <strong>{{ trip.total_minutes }}</strong> 分钟
                    </div>
                </header>
                <el-alert v-if="message" :title="message" type="success" :closable="false" show-icon />
                <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
                <div v-else-if="loading && !trip" class="planner-progress" role="status">
                    <el-skeleton :rows="4" animated />
                    <p>正在安排行程和停留时间…</p>
                </div>
                <template v-else-if="trip?.stops.length">
                    <ol class="planner-stops">
                        <li v-for="(stop, index) in trip.stops" :key="stop.id" class="planner-stop">
                            <span class="planner-number" aria-hidden="true">{{ index + 1 }}</span>
                            <div>
                                <span v-if="index === 0" class="planner-start">行程起点</span>
                                <span v-else class="planner-walk">预计步行 {{ stop.walk_minutes }} 分钟</span>
                                <h3>{{ stop.name }}</h3>
                            </div>
                            <span class="planner-visit">建议停留 {{ stop.visit_minutes }} 分钟</span>
                        </li>
                    </ol>
                    <p class="planner-note">步行时间根据景点直线距离估算，不代表实际道路导航时间。</p>
                    <div class="planner-actions">
                        <el-link
                            v-if="trip.navigation_url"
                            :href="trip.navigation_url"
                            target="_blank"
                            rel="noopener noreferrer"
                            type="primary"
                        >在 Google Maps 中查看路线 ↗</el-link>
                        <el-button
                            :disabled="loading"
                            @click="emit('ask-guide', itineraryQuestion(trip, budgetMinutes))"
                        >问 AI 优化这条路线</el-button>
                        <el-link
                            v-if="account && !account.authenticated"
                            :href="loginUrl"
                            type="primary"
                        >登录后保存行程</el-link>
                        <el-button
                            v-else-if="account?.authenticated && !trip.id"
                            type="primary"
                            :loading="loading"
                            @click="generatePlan(true)"
                        >{{ loading ? '正在保存行程' : '保存行程' }}</el-button>
                        <el-link
                            v-else-if="account?.authenticated && trip.id"
                            :href="`/api/itineraries/${trip.id}/export/`"
                            type="primary"
                        >下载 Markdown ↓</el-link>
                    </div>
                </template>
                <div v-else class="planner-empty" role="status">
                    <svg viewBox="0 0 216 92" aria-hidden="true" fill="none" stroke="currentColor">
                        <path d="M28 68H93C137 68 152 39 114 39H91C53 39 65 16 100 16H184"
                              stroke-width="2" stroke-dasharray="4 5" stroke-linecap="round" />
                        <circle cx="28" cy="68" r="6" fill="var(--gold)" stroke-width="2" />
                        <circle cx="184" cy="16" r="6" fill="var(--green)" stroke-width="2" />
                        <circle cx="184" cy="16" r="12" opacity=".3" />
                        <path d="M15 51V35L28 24L41 35V51H15ZM24 51V41A4 4 0 0 1 32 41V51M28 24V17M24 20H32"
                              stroke-width="2" stroke-linejoin="round" />
                        <path d="M165 72H203M173 72L178 50H190L195 72M175 50H193M179 50V40H189V50M176 40L184 33L192 40Z"
                              stroke-width="2" stroke-linejoin="round" />
                    </svg>
                    <h3>{{ trip ? '当前时间预算无法安排景点' : '从你感兴趣的地方出发' }}</h3>
                    <p>{{ trip ? '请增加可用时间，再试一次。' : '选择兴趣和可用时间，点击「生成行程」查看路线。' }}</p>
                </div>
            </section>
        </div>

        <section v-if="!aiMode && account?.authenticated" class="planner-history" aria-labelledby="planner-history-title">
            <header class="planner-heading">
                <div>
                    <p class="planner-kicker">SAVED WALKS</p>
                    <h2 id="planner-history-title">我的行程</h2>
                </div>
                <span v-if="loading && message" class="planner-note" role="status">正在更新已保存的行程…</span>
            </header>
            <el-alert v-if="savedError" :title="savedError" type="error" :closable="false" show-icon>
                <el-button @click="loadSavedTrips">重试</el-button>
            </el-alert>
            <div v-else-if="savedTrips.length" class="planner-history-list">
                <article v-for="item in savedTrips" :key="item.id" class="planner-history-card">
                    <ol class="planner-sequence">
                        <li v-for="(stop, index) in item.stops" :key="index">
                            <span v-if="index" aria-hidden="true">→</span>
                            {{ stop.name || '景点已移除' }}
                            <small v-if="!stop.enabled && stop.name">已下架</small>
                        </li>
                    </ol>
                    <span class="planner-visit">预计 {{ item.total_minutes }} 分钟</span>
                    <el-link :href="`/api/itineraries/${item.id}/export/`" type="primary">
                        导出 Markdown ↓
                    </el-link>
                </article>
            </div>
            <p v-else-if="!loading || !message" class="planner-history-empty" role="status">
                生成路线后，点击「保存行程」即可在这里查看和导出。
            </p>
        </section>
    </section>
</template>

<style scoped>
.planner-modes {
    display: inline-flex;
    margin-bottom: 16px;
    padding: 4px;
    border: 1px solid var(--line);
    border-radius: 12px;
    background: var(--white);
}
.planner-modes a {
    padding: 8px 20px;
    color: var(--muted);
    font-weight: 650;
    font-size: .9rem;
    text-decoration: none;
    border-radius: 9px;
}
.planner-modes [aria-current] {
    background: var(--green);
    color: var(--white);
}
</style>
