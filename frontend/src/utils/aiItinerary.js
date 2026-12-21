import { ref } from 'vue';

const endpoint = '/api/itineraries/ai/';

// 即使历史草案的汇总标记缺失，也不能给未核验路线展示完整导航。
export function needsVerification(draft) {
    return draft.has_unverified || draft.stops.some((stop) => stop.verified !== true);
}

export function useAiItinerary(csrfToken) {
    const history = ref([]);
    const selected = ref(null);
    const reading = ref(false);
    const generating = ref(false);
    const historyError = ref('');
    const error = ref('');
    const expired = ref(false);

    async function request(options = {}) {
        const response = await fetch(endpoint, { credentials: 'same-origin', ...options });
        const data = await response.json().catch(() => null);
        if (response.status === 401 || response.status === 403) {
            expired.value = true;
            history.value = [];
            selected.value = null;
            throw new Error('登录状态已失效，请重新登录。');
        }
        if (!response.ok) throw new Error(data?.error || 'AI 行程服务暂不可用，请稍后再试。');
        return data;
    }

    async function loadHistory() {
        if (reading.value || generating.value || expired.value) return;
        reading.value = true;
        historyError.value = '';
        try {
            const data = await request();
            if (!Array.isArray(data?.items)) throw new Error('行程历史格式有误。');
            history.value = data.items;
            selected.value = history.value.find((item) => item.id === selected.value?.id)
                ?? history.value[0] ?? null;
        } catch (err) {
            historyError.value = err.message;
        } finally {
            reading.value = false;
        }
    }

    // 仅由生成按钮调用。读取历史、编辑偏好和恢复页面均不提交。
    async function generate(budget, interests, preference) {
        if (reading.value || generating.value || expired.value) return;
        if (!Number.isInteger(budget) || budget < 30 || budget > 480 || preference.length > 300) {
            error.value = '请填写 30–480 分钟的整数预算，额外偏好不超过 300 字。';
            return;
        }
        generating.value = true;
        error.value = '';
        try {
            if (!csrfToken()) await fetch('/api/account/');
            const token = csrfToken();
            if (!token) throw new Error('无法验证登录状态，请刷新页面后重试。');
            const draft = await request({
                method: 'POST',
                headers: { 'Content-Type': 'application/json', 'X-CSRFToken': token },
                body: JSON.stringify({ budget_minutes: budget, interests, request: preference.trim() }),
            });
            if (!Array.isArray(draft?.stops) || !draft.stops.length) {
                throw new Error('未收到有效草案，请先查看历史记录。');
            }
            selected.value = draft;
            history.value = [draft, ...history.value.filter((item) => item.id !== draft.id)].slice(0, 8);
        } catch (err) {
            error.value = err.message;
        } finally {
            generating.value = false;
        }
    }

    return { history, selected, reading, generating, historyError, error, expired, loadHistory, generate };
}
