<script setup>
import { computed, onMounted, ref } from 'vue';

const props = defineProps({
    loginUrl: { type: String, required: true },
});

// 收藏数据
const items = ref([]);
const loading = ref(false);
const error = ref('');
const actionError = ref('');
const needLogin = ref(false);

// 搜索和筛选
const keyword = ref('');
const kindFilter = ref('all');

// 详情弹窗
const selectedItem = ref(null);
const detailVisible = ref(false);

// 收藏操作
const removingId = ref(null);

// 统计
const foodCount = computed(() => items.value.filter((item) => item.kind === 'food').length);
const productCount = computed(() => items.value.filter((item) => item.kind === 'product').length);

// Hero 展示图片
const coverImage = computed(() => items.value.find((item) => item.image_url)?.image_url || '');

// 搜索和分类筛选
const visibleItems = computed(() => {
    const q = keyword.value.trim().toLowerCase();
    return items.value.filter((item) => {
        const matchesKind = kindFilter.value === 'all' || item.kind === kindFilter.value;
        const matchesKeyword =
            !q ||
            [item.name, item.label, item.summary, item.address, item.area_label]
                .filter(Boolean)
                .some((value) => String(value).toLowerCase().includes(q));

        return matchesKind && matchesKeyword;
    });
});

// 获取 CSRF Token
function getCsrfToken() {
    const cookie = document.cookie.split('; ').find((item) => item.startsWith('csrftoken='));
    return cookie ? decodeURIComponent(cookie.split('=')[1]) : '';
}

// 获取收藏列表 GET
async function loadBookmarks() {
    loading.value = true;
    error.value = '';
    needLogin.value = false;

    try {
        const response = await fetch('/api/bookmarks/');

        if (response.status === 401) {
            needLogin.value = true;
            return;
        }

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }
        const data = await response.json();
        items.value = data.items || [];
    } catch (err) {
        error.value = err.message || '获取收藏失败';
    } finally {
        loading.value = false;
    }
}

// 打开详情
function openDetails(item) {
    selectedItem.value = item;
    detailVisible.value = true;
}

// 关闭详情
function closeDetails() {
    detailVisible.value = false;
    selectedItem.value = null;
}

// 取消收藏 DELETE
async function removeBookmark(item) {
    if (removingId.value !== null) return;

    removingId.value = item.id;
    actionError.value = '';

    try {
        const response = await fetch(`/api/listings/${item.id}/bookmark/`, {
            method: 'DELETE',
            headers: { 'X-CSRFToken': getCsrfToken() },
        });

        if (response.status === 401) {
            window.location.href = props.loginUrl;
            return;
        }

        if (!response.ok) {
            throw new Error(`HTTP ${response.status}`);
        }

        // 更新前端收藏列表
        items.value = items.value.filter((place) => place.id !== item.id);

        // 如果正在查看该项目的详情，关闭弹窗
        if (selectedItem.value?.id === item.id) {
            closeDetails();
        }
    } catch (err) {
        actionError.value = err.message || '取消收藏失败';
    } finally {
        removingId.value = null;
    }
}

// 重置筛选
function resetFilters() {
    keyword.value = '';
    kindFilter.value = 'all';
}

onMounted(loadBookmarks);
</script>

<template>
    <section class="bookmark-page" aria-labelledby="bookmark-heading">
        <header class="bookmark-masthead" :class="{ 'has-photo': coverImage }">
            <div class="bookmark-intro">
                <p class="bookmark-kicker">MY COLLECTION · MACAO</p>
                <h1 id="bookmark-heading">我的收藏</h1>
                <p>收藏你的澳门记忆，随时重新发现喜欢的美食与文创。</p>
                <div v-if="!loading && !needLogin && !error" class="bookmark-count" role="status">
                    <span>共 {{ items.length }} 项收藏</span>
                    <span>地道美食 {{ foodCount }}</span>
                    <span>文创手信 {{ productCount }}</span>
                </div>
            </div>
            <div v-if="coverImage" class="bookmark-photo">
                <img :src="coverImage" alt="" />
            </div>
        </header>

        <div v-if="loading" class="bookmark-state" role="status">
            <el-skeleton :rows="3" animated />
            <p>正在加载收藏…</p>
        </div>
        <el-empty v-else-if="needLogin" class="bookmark-state" description="登录后即可查看你的收藏。">
            <el-button tag="a" :href="loginUrl" type="primary">前往登录</el-button>
        </el-empty>
        <div v-else-if="error" class="bookmark-state">
            <el-alert :title="'暂时无法加载收藏 · ' + error" type="error" :closable="false" show-icon />
            <el-button type="primary" @click="loadBookmarks">重试</el-button>
        </div>
        <el-empty
            v-else-if="!items.length"
            class="bookmark-state"
            description="还没有收藏。去「美食与文创」收藏喜欢的店铺与手信吧。"
        />
        <template v-else>
            <div class="bookmark-toolbar">
                <el-input
                    v-model="keyword"
                    aria-label="搜索收藏"
                    placeholder="搜索名称、类别或地址…"
                    clearable
                >
                    <template #prefix><span aria-hidden="true">⌕</span></template>
                </el-input>
                <el-radio-group v-model="kindFilter" aria-label="收藏分类">
                    <el-radio-button value="all">全部 {{ items.length }}</el-radio-button>
                    <el-radio-button value="food">美食 {{ foodCount }}</el-radio-button>
                    <el-radio-button value="product">文创 {{ productCount }}</el-radio-button>
                </el-radio-group>
                <el-button link type="primary" @click="resetFilters">重置筛选</el-button>
            </div>
            <el-alert
                v-if="actionError && !detailVisible"
                class="bookmark-error"
                :title="'取消收藏失败 · ' + actionError"
                type="error"
                :closable="false"
                show-icon
            />
            <div v-if="visibleItems.length" class="bookmark-grid">
                <article v-for="item in visibleItems" :key="item.id" class="bookmark-card">
                    <button
                        type="button"
                        class="bookmark-cover"
                        :aria-label="'查看' + item.name + '详情'"
                        @click="openDetails(item)"
                    >
                        <el-image
                            v-if="item.image_url"
                            :src="item.image_url"
                            alt=""
                            fit="cover"
                            loading="lazy"
                        >
                            <template #error><span class="bookmark-placeholder">澳门</span></template>
                        </el-image>
                        <span v-else class="bookmark-placeholder">澳门</span>
                        <span class="bookmark-kind">
                            {{ item.kind === 'food' ? '地道美食' : '文创手信' }}
                        </span>
                    </button>
                    <p class="bookmark-kicker">
                        {{ item.area_label }} · {{ item.food_group_label || item.label }}
                    </p>
                    <h2>
                        <button type="button" class="bookmark-title" @click="openDetails(item)">
                            {{ item.name }}
                        </button>
                    </h2>
                    <div class="bookmark-meta">
                        <strong>{{ item.rating != null ? `★ ${Number(item.rating).toFixed(1)}` : '暂无评分' }}</strong>
                        <span>{{ item.review_count ?? 0 }} 条评价</span>
                        <span v-if="item.price">{{ item.price }}</span>
                    </div>
                    <p class="bookmark-summary">{{ item.summary }}</p>
                    <div class="bookmark-actions">
                        <el-button type="primary" @click="openDetails(item)">查看详情</el-button>
                        <el-button
                            :loading="removingId === item.id"
                            :disabled="removingId !== null"
                            @click="removeBookmark(item)"
                        >
                            {{ removingId === item.id ? '正在取消' : '取消收藏' }}
                        </el-button>
                    </div>
                </article>
            </div>
            <el-empty v-else class="bookmark-state" description="没有找到符合条件的收藏。">
                <el-button @click="resetFilters">清除筛选</el-button>
            </el-empty>
        </template>

        <el-dialog
            v-model="detailVisible"
            class="bookmark-dialog"
            :title="selectedItem?.name || '收藏详情'"
            width="min(650px, 94vw)"
            top="4vh"
            @closed="selectedItem = null"
        >
            <template v-if="selectedItem">
                <el-image
                    v-if="selectedItem.image_url"
                    :src="selectedItem.image_url"
                    :alt="selectedItem.name"
                    fit="cover"
                    class="bookmark-detail-image"
                >
                    <template #error><span class="bookmark-placeholder">澳门</span></template>
                </el-image>
                <div v-else class="bookmark-detail-image">
                    <span class="bookmark-placeholder">澳门</span>
                </div>
                <p class="bookmark-kicker">
                    {{ selectedItem.kind === 'food' ? '地道美食' : '文创手信' }} · {{ selectedItem.area_label }}
                </p>
                <p>{{ selectedItem.summary }}</p>
                <div v-if="selectedItem.tag_labels?.length" class="bookmark-tags">
                    <el-tag v-for="tag in selectedItem.tag_labels" :key="tag">{{ tag }}</el-tag>
                </div>
                <dl class="bookmark-facts">
                    <div>
                        <dt>类别</dt>
                        <dd>{{ selectedItem.food_group_label || selectedItem.label }}</dd>
                    </div>
                    <div>
                        <dt>评分</dt>
                        <dd>
                            {{ selectedItem.rating != null ? `★ ${Number(selectedItem.rating).toFixed(1)}` : '暂无评分' }}
                            · {{ selectedItem.review_count ?? 0 }} 条评价
                        </dd>
                    </div>
                    <div>
                        <dt>地址</dt>
                        <dd>{{ selectedItem.address || '暂无地址信息' }}</dd>
                    </div>
                    <div v-if="selectedItem.price">
                        <dt>参考价格</dt>
                        <dd>{{ selectedItem.price }}</dd>
                    </div>
                </dl>
                <el-alert
                    v-if="actionError"
                    class="bookmark-error"
                    :title="'取消收藏失败 · ' + actionError"
                    type="error"
                    :closable="false"
                    show-icon
                />
                <div class="bookmark-actions">
                    <el-link
                        v-if="selectedItem.navigation_url"
                        :href="selectedItem.navigation_url"
                        target="_blank"
                        rel="noopener noreferrer"
                        type="primary"
                    >
                        Google Maps 导航 ↗
                    </el-link>
                    <el-button
                        :loading="removingId === selectedItem.id"
                        :disabled="removingId !== null"
                        @click="removeBookmark(selectedItem)"
                    >
                        {{ removingId === selectedItem.id ? '正在取消' : '取消收藏' }}
                    </el-button>
                </div>
            </template>
        </el-dialog>
    </section>
</template>
