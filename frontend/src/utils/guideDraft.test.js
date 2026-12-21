import test from 'node:test';
import assert from 'node:assert/strict';
import { tourRoutes } from '../data/tourRoutes.js';
import {
    attractionQuestion, tourQuestion, itineraryQuestion, saveGuestQuestion, takeGuestQuestion,
} from './guideDraft.js';

test('景点问题包含完整名称，未附加隐藏信息', () => {
    const text = attractionQuestion({ name: '路环三圣宫（金花庙）', id: 101 });
    assert.ok(text.includes('路环三圣宫（金花庙）'));
    assert.ok(!text.includes('101'));
});

test('四条主题路线按页面顺序带入站点，优先使用目录名称', () => {
    for (const tour of tourRoutes) {
        const stops = tour.stops.map((stop, i) => i ? stop : { ...stop, place: { name: '目录首站' } });
        const text = tourQuestion(tour, stops);
        assert.ok(text.includes(tour.name));
        assert.ok(text.includes(['目录首站', ...tour.stops.slice(1).map(stop => stop.name)].join(' → ')));
        assert.ok(text.length <= 400);
    }
});

test('规则行程保留预算、预计时长和每站，长名称不会截断末站或拆开字符', () => {
    const stops = ['甲', '乙', '丙', '丁'].map(name => ({ name: name + '景'.repeat(61) + '🌳'.repeat(28) }));
    const text = itineraryQuestion({ total_minutes: 96, stops }, 125);
    assert.ok(text.includes('125 分钟') && text.includes('96 分钟'));
    assert.match(text, /甲.* → 乙.* → 丙.* → 丁/);
    assert.ok(text.length <= 400);
    assert.doesNotThrow(() => encodeURIComponent(text));
});

test('游客草稿只恢复一次，空白和超长内容不恢复', (t) => {
    const storage = new Map();
    const original = Object.getOwnPropertyDescriptor(globalThis, 'sessionStorage');
    t.after(() => {
        if (original) Object.defineProperty(globalThis, 'sessionStorage', original);
        else delete globalThis.sessionStorage;
    });
    Object.defineProperty(globalThis, 'sessionStorage', {
        configurable: true,
        value: {
            getItem: key => storage.get(key),
            setItem: (key, value) => storage.set(key, value),
            removeItem: key => storage.delete(key),
        },
    });
    const text = '修改后的问题 #1 & 2\n可以步行吗？';
    saveGuestQuestion(text);
    assert.equal(takeGuestQuestion(), text);
    assert.equal(takeGuestQuestion(), '');
    for (const invalid of ['   ', '景'.repeat(401)]) {
        saveGuestQuestion(invalid);
        assert.equal(takeGuestQuestion(), '');
    }
});
