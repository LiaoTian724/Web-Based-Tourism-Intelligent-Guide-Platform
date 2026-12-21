<script setup>
import { computed, nextTick, onBeforeUnmount, ref, watch } from 'vue';

const props = defineProps({
    loginUrl: { type: String, required: true },
    account: { type: Object, default: null },
});

const emit = defineEmits(['login']);
const draft = defineModel('draft', { type: String, required: true });
const sessionLimit = 40;
const prompts = [
    { label: '景点故事', question: '大三巴牌坊为什么只剩一面墙？' },
    { label: '附近美食', question: '参观妈阁庙后，附近有哪些澳门风味？' },
    { label: '步行建议', question: '只有两小时，怎样步行逛氹仔旧城？' },
    { label: '雨天去处', question: '下雨时，澳门有哪些适合慢慢逛的室内地点？' },
];

const sessions = ref([]);
const activeId = ref(null);
const turns = ref([]);
// 新问题归页面草稿所有，历史会话的追问只在当前会话内编辑。
const followUp = ref('');
const question = computed({
    get: () => activeId.value === null ? draft.value : followUp.value,
    set(text) {
        if (activeId.value === null) draft.value = text;
        else followUp.value = text;
    },
});
const atLimit = computed(() => sessions.value.length >= sessionLimit);
const phase = ref('');
const sessionError = ref('');
const historyError = ref('');
const sendError = ref('');
const composer = ref(null);
const form = ref(null);
const transcript = ref(null);
let controller = null;

// 根据当前会话编号显示标题，尚未发送首个问题时使用“新对话”。
const activeTitle = computed(() =>
    sessions.value.find((item) => item.id === activeId.value)?.title || '新对话',
);

// 列表或历史加载失败时先让用户重试，避免把问题误发到其他会话。
const inputDisabled = computed(() => Boolean(phase.value || sessionError.value || historyError.value));

// 从 Django 写入的 Cookie 中读取令牌，供同源 POST 请求验证。
function getCsrfToken() {
    const cookie = document.cookie.split('; ').find((item) => item.startsWith('csrftoken='));
    return cookie ? decodeURIComponent(cookie.slice('csrftoken='.length)) : '';
}

// 统一请求导览接口。有提交数据时使用 POST，缺少令牌时先通过现有账号接口补取。
async function requestGuide(url, signal, payload) {
    const options = { credentials: 'same-origin', signal };
    if (payload !== undefined) {
        let token = getCsrfToken();
        if (!token) {
            await fetch('/api/account/', { credentials: 'same-origin', signal });
            token = getCsrfToken();
        }
        if (!token) throw new Error('无法获取 CSRF 令牌，请刷新页面后重试。');
        options.method = 'POST';
        options.headers = { 'Content-Type': 'application/json', 'X-CSRFToken': token };
        options.body = JSON.stringify(payload);
    }

    const response = await fetch(url, options);
    const data = await response.json().catch(() => null);
    if (!response.ok) {
        const error = typeof data?.error === 'string' && data.error;
        throw new Error(error || `导览请求失败（HTTP ${response.status}），请稍后重试。`);
    }
    if (!data || typeof data !== 'object' || Array.isArray(data)) {
        throw new Error('无法读取导览数据，请稍后重试。');
    }
    return data;
}

// 切换会话、退出登录或卸载组件时取消旧请求，阻止迟到的响应更新页面。
function cancelRequest() {
    controller?.abort();
    controller = null;
    phase.value = '';
}

// 为本次操作分配独立信号，创建会话和提交首个问题共用同一个信号。
function beginRequest(stage) {
    cancelRequest();
    controller = new AbortController();
    phase.value = stage;
    return controller.signal;
}

// 等待页面导航及会话列表排版结束，再显示草稿，避免自动弹出手机键盘。
function revealDraft() {
    if (!draft.value) return;
    requestAnimationFrame(() => {
        if (draft.value && activeId.value === null) {
            form.value?.scrollIntoView({ block: 'nearest' });
        }
    });
}

// 加载账户和重试时保留新问题，避免最近的历史会话接收联动草稿。
async function loadSessions() {
    sessions.value = [];
    activeId.value = null;
    turns.value = [];
    followUp.value = '';
    sessionError.value = '';
    historyError.value = '';
    sendError.value = '';
    if (!props.account?.authenticated) {
        cancelRequest();
        revealDraft();
        return;
    }

    const signal = beginRequest('sessions');
    try {
        const data = await requestGuide('/api/guide/sessions/', signal);
        if (signal.aborted) return;
        if (!Array.isArray(data.items)) throw new Error('无法读取会话列表。');
        sessions.value = data.items;
    } catch (err) {
        if (!signal.aborted) sessionError.value = err.message;
    } finally {
        if (!signal.aborted) phase.value = '';
    }
    // 后端已按最近更新时间倒序排列。
    if (signal.aborted) return;
    if (draft.value) revealDraft();
    else if (sessions.value.length) {
        await selectSession(sessions.value[0].id);
    }
}

// 清空旧内容后按编号读取历史。传入 null 只打开本地草稿，不创建数据库记录。
async function selectSession(id) {
    if (!props.account?.authenticated || phase.value === 'sending') return;
    if (id === null && activeId.value === null) draft.value = '';
    activeId.value = id;
    turns.value = [];
    followUp.value = '';
    historyError.value = '';
    sendError.value = '';
    if (id === null) {
        cancelRequest();
        await nextTick();
        composer.value?.focus();
        return;
    }

    const signal = beginRequest('history');
    try {
        const data = await requestGuide(`/api/guide/?session=${encodeURIComponent(id)}`, signal);
        if (signal.aborted) return;
        if (!Array.isArray(data.items)) throw new Error('无法读取对话记录。');
        turns.value = data.items;
    } catch (err) {
        if (!signal.aborted) historyError.value = err.message;
    } finally {
        if (!signal.aborted) phase.value = '';
    }
    await nextTick();
    if (!signal.aborted && transcript.value) {
        transcript.value.scrollTop = transcript.value.scrollHeight;
    }
}

// 会话达到上限后，只有用户明确选择并确认才将草稿带入已有对话。
function useDraftHere() {
    if (inputDisabled.value || activeId.value === null || followUp.value) return;
    followUp.value = draft.value;
    draft.value = '';
    composer.value?.focus();
}

// 将示例问题填入输入框供用户编辑，不自动发送，也不消耗额度。
function choosePrompt(text) {
    if (inputDisabled.value) return;
    question.value = text;
    composer.value?.focus();
}

// 首次发送时先保存会话编号。提问失败时保留编号和草稿，重试不会重复创建会话。
async function sendQuestion() {
    const text = question.value.trim();
    if (!props.account?.authenticated || inputDisabled.value || !text || text.length > 400) return;
    if (activeId.value === null && atLimit.value) return;

    const signal = beginRequest('sending');
    sendError.value = '';
    try {
        if (activeId.value === null) {
            const session = await requestGuide('/api/guide/sessions/', signal, {});
            if (signal.aborted) return;
            if (!Number.isInteger(session.id)) throw new Error('未能获取新会话编号。');
            // 首次提交失败时，保留原文供用户在刚创建的会话中修改和重试。
            followUp.value = question.value;
            draft.value = '';
            activeId.value = session.id;
            sessions.value.unshift(session);
        }

        const result = await requestGuide('/api/guide/', signal, {
            question: text,
            session: activeId.value,
        });
        if (signal.aborted) return;
        if (result.session?.id !== activeId.value || typeof result.answer !== 'string') {
            throw new Error('无法读取导览回复，请重新加载会话。');
        }
        turns.value.push(result);
        sessions.value = [
            result.session,
            ...sessions.value.filter((item) => item.id !== result.session.id),
        ];
        question.value = '';
        await nextTick();
        const log = transcript.value;
        if (log) log.scrollTop = log.lastElementChild?.offsetTop || 0;
    } catch (err) {
        if (!signal.aborted) sendError.value = err.message;
    } finally {
        if (!signal.aborted) phase.value = '';
    }
}

// 首次挂载及父组件更新登录信息时同步导览内容。
watch(() => props.account, loadSessions, { immediate: true, deep: true });
onBeforeUnmount(cancelRequest);
</script>

<template>
    <section class="guide-page" aria-labelledby="guide-title">
        <header class="guide-masthead">
            <div>
                <p class="guide-kicker">MACAO · AI GUIDE</p>
                <h1 id="guide-title">问澳门向导</h1>
                <p>从一座教堂的故事到街角的地道小吃，问问下一站去哪儿。</p>
            </div>
            <svg viewBox="0 0 300 155" fill="none" stroke="currentColor" aria-hidden="true">
                <path d="M0 154h300M22 146h256M43 138h214M62 130h176M85 122h130
                    M90 122V86h120v36M84 86h132M89 81h122M95 81V75l17-18V49h76v8l17 18v6
                    M106 49h88M111 44h78M119 44V32l31-17 31 17v12M150 15V3m-5 5h10
                    M122 33l28-15 28 15ZM112 77h76M119 54h62M136 33v11m28-11v11
                    M99 86v36m5-36v36m23-36v36m5-36v36m36-36v36m5-36v36m23-36v36m5-36v36
                    M109 122v-17a7 7 0 0 1 14 0v17m17 0v-19a10 10 0 0 1 20 0v19m17 0v-17a7 7 0 0 1 14 0v17
                    M118 76V55m16 0v21m32 0V55m16 0v21M143 76V65a7 7 0 0 1 14 0v11" />
                <circle cx="150" cy="38" r="4" />
                <path d="M33 97h30M48 82v30m181-58h20m-10-10v20M62 42h10m-5-5v10" />
            </svg>
        </header>

        <section class="guide-prompts" aria-labelledby="guide-prompts-title">
            <h2 id="guide-prompts-title">可以从这些问题开始</h2>
            <button
                v-for="prompt in prompts"
                :key="prompt.label"
                type="button"
                :disabled="inputDisabled"
                @click="choosePrompt(prompt.question)"
            >
                <strong>{{ prompt.label }} <span aria-hidden="true">↘</span></strong>
                {{ prompt.question }}
            </button>
        </section>

        <div class="guide-layout" :class="{ 'guide-with-sessions': account?.authenticated }">
            <aside v-if="account?.authenticated" class="guide-sidebar" aria-label="我的会话">
                <header>
                    <h2>我的会话</h2>
                    <small v-if="phase !== 'sessions' && !sessionError">
                        {{ sessions.length }} / {{ sessionLimit }}
                    </small>
                </header>
                <el-button
                    :disabled="!!sessionError || phase === 'sessions' || phase === 'sending' || (atLimit && !draft)"
                    @click="selectSession(null)"
                >
                    {{ !draft ? '＋ 新对话' : activeId === null ? '清空草稿' : '返回问题草稿' }}
                </el-button>
                <p v-if="phase === 'sessions'" role="status">正在加载会话…</p>
                <el-alert v-else-if="sessionError" type="error" :title="sessionError" :closable="false">
                    <el-button link @click="loadSessions">重试</el-button>
                </el-alert>
                <p v-else-if="!sessions.length">发送第一个问题后，对话会保存在这里。</p>
                <template v-else>
                    <p v-if="atLimit">已达 40 个会话上限，请选择已有会话继续提问。</p>
                    <ul>
                        <li v-for="session in sessions" :key="session.id">
                            <button
                                type="button"
                                :title="session.title"
                                :aria-pressed="activeId === session.id"
                                :disabled="phase === 'sending'"
                                @click="selectSession(session.id)"
                            >
                                <span>{{ session.title }}</span>
                            </button>
                        </li>
                    </ul>
                </template>
            </aside>

            <section class="guide-conversation" aria-labelledby="guide-chat-title">
                <h2 id="guide-chat-title">{{ account?.authenticated ? activeTitle : '开启导览' }}</h2>
                <p v-if="!account?.authenticated" class="guide-note">
                    登录后即可向澳门向导提问，随时回来继续之前的对话。
                </p>
                <p v-else-if="phase === 'history'" class="guide-note" role="status">正在加载对话记录…</p>
                <el-alert v-else-if="historyError" type="error" :title="historyError" :closable="false">
                    <el-button link @click="selectSession(activeId)">重新加载</el-button>
                </el-alert>
                <div
                    v-else-if="turns.length"
                    ref="transcript"
                    class="guide-transcript"
                    role="log"
                    aria-label="导览对话"
                    tabindex="0"
                >
                    <article v-for="turn in turns" :key="turn.id" class="guide-turn">
                        <div class="guide-question"><strong>你</strong><p>{{ turn.question }}</p></div>
                        <div class="guide-answer"><strong>澳门向导</strong><p>{{ turn.answer }}</p></div>
                    </article>
                </div>
                <p v-else-if="!draft && !sessionError && !phase" class="guide-note">
                    选择一个示例，或写下你想了解的澳门故事。
                </p>

                <el-alert v-if="sendError" :title="sendError" type="error" :closable="false" show-icon />
                <p v-if="activeId === null && draft" class="guide-note">
                    {{ atLimit ? '会话已满，请先选择已有会话，再将草稿带入。' : '问题草稿可编辑，点击“发送问题”后才会提交。' }}
                </p>
                <el-button
                    v-else-if="atLimit && draft && activeId !== null"
                    link type="primary"
                    :disabled="inputDisabled || !!followUp"
                    @click="useDraftHere"
                >将草稿带入当前会话</el-button>
                <form ref="form" class="guide-composer" @submit.prevent="sendQuestion">
                    <el-input
                        ref="composer"
                        v-model="question"
                        type="textarea"
                        aria-label="你的问题"
                        :rows="3"
                        :maxlength="400"
                        show-word-limit
                        :disabled="inputDisabled"
                        placeholder="想了解哪个景点、街区或澳门美食？"
                    />
                    <div class="guide-actions">
                        <p>AI 导览与 AI 行程共用额度，过去 24 小时内每个账号最多 12 次请求。</p>
                        <el-button
                            v-if="account?.authenticated"
                            type="primary"
                            native-type="submit"
                            :loading="phase === 'sending'"
                            :disabled="inputDisabled || !question.trim() || (activeId === null && atLimit)"
                        >{{ phase === 'sending' ? '正在回复…' : '发送问题' }}</el-button>
                        <a v-else :href="loginUrl" @click="emit('login')">登录使用</a>
                    </div>
                </form>
            </section>
        </div>
    </section>
</template>
