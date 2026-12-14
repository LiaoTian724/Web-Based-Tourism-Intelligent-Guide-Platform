<script setup>
import { computed, onMounted, ref } from 'vue';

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
            window.location.href = '/accounts/login/?next=/';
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
    <section class="bookmark-page">
        <!-- 页面 Hero -->
        <header class="bookmark-masthead" :class="{ 'has-photo': coverImage }">
            <div class="bookmark-masthead-copy">
                <p class="eyebrow">MY COLLECTION</p>
                <h1>收藏你的澳门记忆。</h1>
                <p>保存喜欢的本地美食与特色文创， 随时重新发现澳门的城市风味。</p>

                <p v-if="!loading" class="bookmark-count">
                    {{ items.length }} 项收藏 · {{ foodCount }} 个美食 · {{ productCount }} 个文创
                </p>
            </div>

            <div v-if="coverImage" class="bookmark-masthead-photo">
                <img :src="coverImage" alt="" />
            </div>
        </header>

        <!-- 搜索和分类 -->
        <el-card shadow="never" class="bookmark-toolbar">
            <el-input v-model="keyword" placeholder="搜索名称、类别或地址..." clearable />

            <el-radio-group v-model="kindFilter">
                <el-radio-button value="all"> 全部 {{ items.length }} </el-radio-button>
                <el-radio-button value="food"> 美食 {{ foodCount }} </el-radio-button>
                <el-radio-button value="product"> 文创 {{ productCount }} </el-radio-button>
            </el-radio-group>

            <el-button @click="resetFilters"> 重置筛选 </el-button>
        </el-card>

        <!-- 登录状态 -->
        <el-empty v-if="needLogin" description="登录后才能查看自己的收藏。">
            <el-link href="/accounts/login/?next=/" type="primary"> 前往登录 </el-link>
        </el-empty>

        <template v-else>
            <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon>
                <el-button @click="loadBookmarks"> 重试 </el-button>
            </el-alert>

            <el-alert
                v-if="actionError"
                :title="actionError"
                type="error"
                :closable="false"
                show-icon
            />

            <!-- 收藏卡片 -->
            <div v-loading="loading" class="loading-region">
                <el-row v-if="visibleItems.length" :gutter="20" class="card-row">
                    <el-col v-for="item in visibleItems" :key="item.id" :xs="24" :sm="12" :lg="8">
                        <el-card shadow="hover" class="bookmark-card">
                            <!-- 图片 -->
                            <button class="bookmark-cover" type="button" @click="openDetails(item)">
                                <img
                                    v-if="item.image_url"
                                    :src="item.image_url"
                                    :alt="item.name"
                                    loading="lazy"
                                />

                                <span v-else class="image-placeholder"> 澳门 </span>

                                <span class="bookmark-kind">
                                    {{ item.kind === 'food' ? '地道美食' : '文创手信' }}
                                </span>
                            </button>

                            <div class="bookmark-card-body">
                                <p class="kicker">
                                    {{ item.area_label }}
                                    ·
                                    {{ item.food_group_label || item.label }}
                                </p>

                                <h3>
                                    <button class="bookmark-title" @click="openDetails(item)">
                                        {{ item.name }}
                                    </button>
                                </h3>

                                <div class="bookmark-metadata">
                                    <span v-if="item.rating != null">
                                        ★ {{ Number(item.rating).toFixed(1) }}
                                    </span>

                                    <span v-if="item.review_count">
                                        {{ item.review_count }} 条评价
                                    </span>

                                    <span v-if="item.price">
                                        {{ item.price }}
                                    </span>
                                </div>

                                <p class="summary">{{ item.summary }}</p>
                                <div class="bookmark-actions">
                                    <el-button type="primary" @click="openDetails(item)">
                                        查看详情
                                    </el-button>

                                    <el-button
                                        :loading="removingId === item.id"
                                        :disabled="removingId !== null"
                                        @click="removeBookmark(item)"
                                    >
                                        取消收藏
                                    </el-button>
                                </div>
                            </div>
                        </el-card>
                    </el-col>
                </el-row>

                <el-empty
                    v-else-if="!loading && !error && !items.length"
                    description="你还没有收藏内容，去探索澳门吧！"
                />

                <el-empty v-else-if="!loading && !error" description="没有找到符合条件的收藏。">
                    <el-button @click="resetFilters"> 清除筛选 </el-button>
                </el-empty>
            </div>
        </template>

        <!-- 详情弹窗 -->
        <el-dialog
            v-model="detailVisible"
            :title="selectedItem?.name || '收藏详情'"
            width="min(650px, 92vw)"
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
                    <template #error>
                        <div class="image-placeholder">澳门</div>
                    </template>
                </el-image>

                <div v-else class="bookmark-detail-placeholder">澳门</div>

                <div class="bookmark-detail-body">
                    <el-space wrap>
                        <el-tag>
                            {{ selectedItem.kind === 'food' ? '地道美食' : '文创手信' }}
                        </el-tag>

                        <el-tag type="info">
                            {{ selectedItem.area_label }}
                        </el-tag>

                        <el-tag>
                            {{ selectedItem.food_group_label || selectedItem.label }}
                        </el-tag>
                    </el-space>

                    <p>{{ selectedItem.summary }}</p>

                    <el-space wrap>
                        <el-tag
                            v-for="tag in selectedItem.tag_labels || []"
                            :key="tag"
                            type="success"
                        >
                            {{ tag }}
                        </el-tag>
                    </el-space>

                    <el-descriptions :column="1" border class="section-gap">
                        <el-descriptions-item label="地址">
                            {{ selectedItem.address || '暂无地址信息' }}
                        </el-descriptions-item>

                        <el-descriptions-item label="类别">
                            {{ selectedItem.food_group_label || selectedItem.label }}
                        </el-descriptions-item>

                        <el-descriptions-item v-if="selectedItem.price" label="参考价格">
                            {{ selectedItem.price }}
                        </el-descriptions-item>

                        <el-descriptions-item v-if="selectedItem.rating != null" label="评分">
                            ★ {{ Number(selectedItem.rating).toFixed(1) }} （{{
                                selectedItem.review_count
                            }}
                            条评价）
                        </el-descriptions-item>
                    </el-descriptions>

                    <el-space wrap class="section-gap">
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
                            取消收藏
                        </el-button>
                    </el-space>
                </div>
            </template>
        </el-dialog>
    </section>
</template>
