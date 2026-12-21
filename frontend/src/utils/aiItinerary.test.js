import test from 'node:test';
import assert from 'node:assert/strict';
import { needsVerification, useAiItinerary } from './aiItinerary.js';
import { readRoute, accountUrl } from './navigation.js';

const draft = (id) => ({ id, stops: [{ verified: true }, { verified: true }] });
const reply = (data, status = 200) => Response.json(data, { status });
const planner = () => useAiItinerary(() => 'csrf');

test('AI 页面和登录返回保留模式，规则入口保持原样', () => {
    const hash = '#planner/ai';
    assert.deepEqual(readRoute(hash), { page: 'planner', ai: true });
    assert.deepEqual(readRoute('#planner'), { page: 'planner' });
    assert.equal(new URL(accountUrl('login', hash), 'https://example.com').searchParams.get('next'), '/' + hash);
});

test('读取历史只发 GET，主动生成一次并防止重复提交，最多显示八条', async (t) => {
    const items = Array.from({ length: 8 }, (_, i) => draft(8 - i));
    const fetch = t.mock.method(globalThis, 'fetch', async (_, options) =>
        reply(options.method === 'POST' ? draft(9) : { items }));
    const ai = planner();
    assert.equal(fetch.mock.callCount(), 0);
    await ai.loadHistory();
    assert.equal(ai.selected.value.id, 8);
    assert.equal(fetch.mock.calls[0].arguments[1].method, undefined);
    const pending = ai.generate(90, ['history'], '  老街  ');
    assert.ok(ai.generating.value);
    await ai.generate(90, [], '');
    await pending;
    assert.equal(fetch.mock.callCount(), 2);
    const [url, options] = fetch.mock.calls[1].arguments;
    assert.equal(url, '/api/itineraries/ai/');
    assert.equal(options.method, 'POST');
    assert.equal(options.headers['X-CSRFToken'], 'csrf');
    assert.deepEqual(JSON.parse(options.body), { budget_minutes: 90, interests: ['history'], request: '老街' });
    assert.deepEqual(ai.history.value.map((item) => item.id), [9, 8, 7, 6, 5, 4, 3, 2]);
    assert.equal(ai.selected.value.id, 9);
    assert.equal(ai.generating.value, false);
});

test('越界输入及缺失 CSRF 不触发生成', async (t) => {
    const fetch = t.mock.method(globalThis, 'fetch', async () => reply({}));
    const ai = useAiItinerary(() => '');
    for (const minutes of [29, 481, 30.5, undefined]) await ai.generate(minutes, [], '');
    await ai.generate(90, [], '字'.repeat(301));
    assert.equal(fetch.mock.callCount(), 0);
    await ai.generate(90, [], '');
    assert.equal(fetch.mock.callCount(), 1);
    assert.equal(fetch.mock.calls[0].arguments[0], '/api/account/');
    assert.ok(ai.error.value);
});

test('额度不足或服务异常保留上次结果，无自动重试，登录失效清理私人数据', async (t) => {
    let status = 200;
    const fetch = t.mock.method(globalThis, 'fetch', async () =>
        reply(status === 200 ? { items: [draft(1)] } : { error: String(status) }, status));
    const ai = planner();
    await ai.loadHistory();
    for (status of [400, 429, 502, 503]) {
        await ai.generate(30, [], '');
        assert.equal(ai.error.value, String(status));
        assert.equal(ai.selected.value.id, 1);
        assert.equal(ai.generating.value, false);
    }
    status = 401;
    await ai.generate(480, [], '');
    assert.equal(fetch.mock.callCount(), 6);
    assert.ok(ai.expired.value);
    assert.deepEqual(ai.history.value, []);
    assert.equal(ai.selected.value, null);
});

test('历史读取失败可单独重试', async (t) => {
    const fetch = t.mock.method(globalThis, 'fetch', async () => reply({ items: [] }));
    fetch.mock.mockImplementationOnce(async () => { throw new Error('网络中断'); });
    const ai = planner();
    await ai.loadHistory();
    assert.equal(ai.historyError.value, '网络中断');
    await ai.loadHistory();
    assert.equal(ai.historyError.value, '');
    assert.equal(ai.selected.value, null);
    assert.ok(fetch.mock.calls.every((call) => !call.arguments[1].method));
});

test('汇总或任意站点未核验时禁止完整导航', () => {
    assert.equal(needsVerification(draft(1)), false);
    assert.ok(needsVerification({ ...draft(1), has_unverified: true }));
    assert.ok(needsVerification({ has_unverified: false, stops: [{ verified: true }, { verified: false }] }));
});
