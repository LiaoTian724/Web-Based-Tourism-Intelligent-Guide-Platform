<script setup>
import { onMounted, onUnmounted, onUpdated, ref } from 'vue';

defineProps({ label: { type: String, required: true } });

const track = ref(null);
const canGoBack = ref(false);   // 是否还能向上滚动
const canGoForward = ref(false);  // 是否还能向下滚动
let observer;

// 检查当前滚动容器的位置，判断是否还能继续向上或向下滚动
function sync() {
    const { scrollTop, clientHeight, scrollHeight } = track.value;
    canGoBack.value = scrollTop > 2;
    canGoForward.value = scrollTop + clientHeight < scrollHeight - 2;
}

// 这个函数负责真正执行滚动
function slide(direction) {
    track.value.scrollBy({
        top: direction * track.value.clientHeight * 0.8,
        behavior: matchMedia('(prefers-reduced-motion: reduce)').matches ? 'auto' : 'smooth',
    });
}

onMounted(() => {
    observer = new ResizeObserver(sync);
    observer.observe(track.value);
    sync();
});
onUpdated(sync);
onUnmounted(() => observer.disconnect());
</script>

<template>
    <div class="home-rail">
        <div v-if="canGoBack || canGoForward" class="home-controls">
            <el-button :aria-label="label + '向上滚动'" :disabled="!canGoBack" @click="slide(-1)"
                >↑</el-button
            >
            <el-button :aria-label="label + '向下滚动'" :disabled="!canGoForward" @click="slide(1)"
                >↓</el-button
            >
        </div>
        <div
            ref="track"
            class="home-track"
            role="region"
            :aria-label="label"
            tabindex="0"
            @scroll.passive="sync"
            @keydown.up.self.prevent="slide(-1)"
            @keydown.down.self.prevent="slide(1)"
        >
            <slot />
        </div>
    </div>
</template>
