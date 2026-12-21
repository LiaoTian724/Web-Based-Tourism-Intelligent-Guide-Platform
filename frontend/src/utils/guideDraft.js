// 给每一站保留位置，避免超长名称挤掉末站、预算或问题正文。
function stopNames(stops) {
    return stops.map((stop) => {
        const name = stop.place?.name || stop.name;
        if (name.length <= 64) return name;
        let short = '';
        for (const char of name) {
            if (short.length + char.length > 63) break;
            short += char;
        }
        return short + '…';
    }).join(' → ');
}

export function attractionQuestion(place) {
    return `我想参观「${place.name}」。这里有哪些值得了解的历史故事和容易错过的细节？`;
}

export function tourQuestion(tour, stops) {
    return `我想走「${tour.name}」，路线是${stopNames(stops)}。请按顺序介绍沿途亮点，并推荐适合休息的地方。`;
}

export function itineraryQuestion(trip, budget) {
    return `我有 ${budget} 分钟，计划按这个顺序步行：${stopNames(trip.stops)}。预计共 ${trip.total_minutes} 分钟。请帮我看看时间安排是否合理，怎样调整路线或停留时间更合适？`;
}

// 只在游客前往登录或注册时临时传递文本，不把问题写入网址或会话历史。
const key = 'macau.guide.guest-question';

export function saveGuestQuestion(text) {
    try {
        if (text.trim()) sessionStorage.setItem(key, text);
        else sessionStorage.removeItem(key);
    } catch {
        // 浏览器可能禁用存储，仍允许登录。
    }
}

export function takeGuestQuestion() {
    try {
        const text = sessionStorage.getItem(key);
        sessionStorage.removeItem(key);
        return text && text.length <= 400 ? text : '';
    } catch {
        return '';
    }
}
