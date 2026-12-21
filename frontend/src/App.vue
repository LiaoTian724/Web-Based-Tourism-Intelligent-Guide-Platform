<script setup>
import { ref, onMounted, onBeforeUnmount, computed, nextTick } from 'vue';
import { attractionQuestion, saveGuestQuestion, takeGuestQuestion } from './utils/guideDraft.js';
import { readRoute, accountUrl } from './utils/navigation.js';
import AttractionGallery from './components/AttractionGallery.vue';
import AttractionMap from './components/AttractionMap.vue';
import LocalListings from './components/LocalListings.vue';
import MyBookmarks from './components/MyBookmarks.vue';
import ItineraryPlanner from './components/ItineraryPlanner.vue';
import GuidePanel from './components/GuidePanel.vue';
import HomePage from './components/HomePage.vue';
import { recordDetailView } from './utils/interactions.js';

// 景点数据
// 完整景点目录
const allAttractions = ref([]);
// 当前筛选后的景点
const attractions = ref([]);

// 用户信息
const account = ref(null);
const accountReady = ref(null);
const csrfToken = ref('');
const accountError = ref(false);

// 搜索条件
const keyword = ref('');
const region = ref('');
const category = ref('');
const theme = ref('');
const lessKnownOnly = ref(false);

// 最后一次成功查询使用的参数
const appliedQuery = ref(null);

// 页面状态
const loading = ref(false);
const error = ref('');

// 区域选项
const regions = [
    { value: '', label: '全部区域' },
    {
        value: 'peninsula',
        label: '澳门半岛',
        description: '探索澳门历史城区、世界遗产与传统街巷。',
    },
    {
        value: 'taipa',
        label: '氹仔',
        description: '漫步旧城街巷，感受葡式建筑与本地生活。',
    },
    {
        value: 'coloane',
        label: '路环',
        description: '探索海滨村落、自然景观与悠闲的岛屿生活。',
    },
];

// 分类选项
const categories = [
    { value: '', label: '全部分类' },
    { value: 'history', label: '历史建筑' },
    { value: 'culture', label: '文化地标' },
    { value: 'photography', label: '摄影打卡' },
    { value: 'food', label: '美食体验' },
];
const themes = [
    { value: '', label: '全部主题' },
    { value: 'heritage', label: '澳门世界遗产' },
    { value: 'museums', label: '博物馆及展览厅' },
    { value: 'churches', label: '教堂' },
    { value: 'temples', label: '庙宇' },
    { value: 'parks', label: '公园' },
    { value: 'fortresses', label: '炮台' },
    { value: 'other', label: '其他景点' },
];

// 标题与封面跟随已提交的筛选，避免编辑表单时与当前结果不一致。
const attractionMasthead = computed(() => {
    const query = new URLSearchParams(appliedQuery.value || '');
    const title = themes.find((item) => item.value === query.get('theme'))?.label
        || regions.find((item) => item.value === query.get('region'))?.label
        || categories.find((item) => item.value === query.get('category'))?.label
        || '观光景点';
    const square = allAttractions.value.find((place) => place.artwork === 'senado')?.image_url;
    const cover = attractions.value.find((place) => place.image_url)?.image_url;
    return { title, image: appliedQuery.value ? cover || square : square || cover };
});

const mapArea = ref(null);
const resultList = ref(null);

// 页面和已提交的筛选以地址为准，编辑中的表单不会改动历史记录。
const filters = { region: regions, category: categories, theme: themes };
const hash = ref(window.location.hash);
const route = computed(() => readRoute(hash.value, filters));
const activePage = computed(() => route.value.page);
const loginUrl = computed(() => accountUrl('login', hash.value));

const guideDraft = ref(activePage.value === 'guide' ? takeGuestQuestion() : '');

function askGuide(text) {
    detailVisible.value = false;
    guideDraft.value = text;
    navigate('guide');
}

function rememberGuestQuestion() {
    if (activePage.value === 'guide' && !account.value?.authenticated) {
        saveGuestQuestion(guideDraft.value);
    }
}

function navigate(path) {
    window.location.hash = path;
}

// 从主导航返回景点页时沿用上次成功提交的查询。
function selectPage(page) {
    if (page === activePage.value && !route.value.tour && !route.value.anchor) return;
    navigate(page === 'attractions' && appliedQuery.value ? page + '?' + appliedQuery.value : page);
}

async function syncRoute() {
    const previous = route.value;
    hash.value = window.location.hash;
    const current = route.value;
    detailVisible.value = false;
    if (current.params) applyFilters(current.params);

    await nextTick();
    if (current !== route.value) return;
    if (current.anchor) {
        document.getElementById(current.anchor)?.scrollIntoView();
    } else if (previous.tour && current.page === 'home' && !current.tour) {
        document.getElementById('home-walk-' + previous.tour.id)?.focus();
    } else if (previous.page !== current.page || previous.tour !== current.tour || previous.anchor) {
        document.querySelector('.site-main')?.focus({ preventScroll: true });
        window.scrollTo(0, 0);
    }
}

// 从景点卡片选中指定景点，等待页面更新后将地图滚动到可见区域。
async function locateOnMap(id) {
    selectAttraction(id);
    await nextTick();
    mapArea.value?.scrollIntoView({ block: 'nearest' });
}

// 点击地图标记时选中对应景点，并在列表内滚动到高亮的卡片。
async function selectFromMap(id) {
    selectAttraction(id);
    await nextTick();
    // 仅滚动列表，避免手机上点击标记时把地图移出视口。
    const list = resultList.value;
    const card = list?.querySelector('.is-selected');
    if (!card) return;
    const top = card.offsetTop - list.scrollTop;
    if (top < 0 || top + card.offsetHeight > list.clientHeight) {
        list.scrollTop = card.offsetTop - 3;
    }
}

// 当前选中的景点
const selectedId = ref(null);
const detailPlace = ref(null);
const detailVisible = ref(false);

// 根据 ID 找到景点
const selectedPlace = computed(() => {
    return attractions.value.find((place) => place.id === selectedId.value) || null;
});

// 选择景点
function selectAttraction(id) {
    selectedId.value = id;
}

// 打开景点详情弹窗，并根据账号的登录状态异步记录这次浏览。
function openAttractionDetails(place) {
    detailPlace.value = place;
    detailVisible.value = true;
    void recordDetailView({
        account: account.value ?? accountReady.value,
        targetType: 'attraction',
        targetId: place.id,
    });
}

// 地图地区只改变已提交查询中的地区，保留其他筛选及历史记录。
function changeMapRegion(value) {
    const params = new URLSearchParams(route.value.params);
    if (value) params.set('region', value);
    else params.delete('region');
    selectedId.value = null;
    navigate('attractions' + (params.size ? '?' + params : ''));
}

// 将非空的搜索词和已选筛选条件转换为景点查询接口使用的 URL 参数。
function buildAttractionParams() {
    const params = new URLSearchParams();

    if (keyword.value.trim()) {
        params.set('q', keyword.value.trim());
    }
    if (region.value) {
        params.set('region', region.value);
    }
    if (category.value) {
        params.set('category', category.value);
    }
    if (theme.value) {
        params.set('theme', theme.value);
    }
    if (lessKnownOnly.value) {
        params.set('less_known', '1');
    }

    return params;
}

// 根据最后一次成功查询生成导出地址
const exportUrl = computed(() => {
    const query = appliedQuery.value;
    if (query === null) {
        return '';
    }
    return query ? `/api/attractions/export/?${query}` : '/api/attractions/export/';
});

// 全量目录同时供首页、路线和美食使用，不能被景点筛选请求取消。
async function requestPlaces(query, signal) {
    const response = await fetch('/api/attractions/' + (query ? '?' + query : ''), { signal });
    if (!response.ok) throw new Error('获取景点失败');
    const result = await response.json();
    return result.items || [];
}

let catalogueRequest;
function loadCatalogue() {
    if (!catalogueRequest) {
        catalogueRequest = requestPlaces('').then((items) => {
            allAttractions.value = items;
            return items;
        }).finally(() => {
            catalogueRequest = null;
        });
    }
    return catalogueRequest;
}

// 切换筛选或浏览历史时只允许最后一次请求更新结果。
let searchController;
async function fetchAttractions(params = new URLSearchParams()) {
    searchController?.abort();
    const controller = new AbortController();
    searchController = controller;
    loading.value = true;
    error.value = '';

    const query = params.toString();
    try {
        const items = query ? await requestPlaces(query, controller.signal) : await loadCatalogue();
        if (controller.signal.aborted) return;
        attractions.value = items;
        appliedQuery.value = query; // 保存当前搜索条件

        // 检查之前选中的景点是否还在列表中
        if (selectedId.value !== null) {
            let found = false;

            for (const place of items) {
                if (place.id === selectedId.value) {
                    found = true;
                    break;
                }
            }

            // 如果找不到之前选中的景点，就取消选择
            if (!found) {
                selectedId.value = null;
            }
        }
    } catch (err) {
        if (controller.signal.aborted) return;
        error.value = err.message || '获取景点失败';
        console.error(err);
    } finally {
        if (!controller.signal.aborted) loading.value = false;
    }
}

function applyFilters(params) {
    keyword.value = params.get('q') || '';
    region.value = params.get('region') || '';
    category.value = params.get('category') || '';
    theme.value = params.get('theme') || '';
    lessKnownOnly.value = params.has('less_known');
    fetchAttractions(params);
}

function loadAttractions() {
    const params = buildAttractionParams();
    const path = 'attractions' + (params.size ? '?' + params : '');
    if (hash.value === '#' + path) {
        applyFilters(route.value.params);
    } else {
        navigate(path);
    }
}

// 重置筛选
function resetFilters() {
    keyword.value = '';
    region.value = '';
    category.value = '';
    theme.value = '';
    lessKnownOnly.value = false;
    loadAttractions();
}

// 首页进入景点探索
function exploreAttractions({ region: selectedRegion = '', theme: selectedTheme = '' } = {}) {
    keyword.value = '';
    region.value = selectedRegion;
    category.value = '';
    theme.value = selectedTheme;
    lessKnownOnly.value = false;

    selectedId.value = null;
    loadAttractions();
}

// 从主题卡片进入
function exploreTheme(selectedTheme) {
    exploreAttractions({ theme: selectedTheme });
}

// 从区域卡片进入
function exploreRegion(selectedRegion) {
    exploreAttractions({ region: selectedRegion });
}

// 获取当前登录用户
async function loadAccount() {
    try {
        const response = await fetch('/api/account/', {
            method: 'GET',
        });

        if (!response.ok) {
            throw new Error('获取用户信息失败');
        }
        account.value = await response.json();
        const cookie = document.cookie.split('; ').find((item) => item.startsWith('csrftoken='));
        csrfToken.value = cookie ? decodeURIComponent(cookie.split('=')[1]) : '';
    } catch (err) {
        accountError.value = true;
        console.error(err);
    }
    return account.value;
}

// 页面加载后获取数据
onMounted(() => {
    window.addEventListener('hashchange', syncRoute);
    if (route.value.params) {
        if (route.value.params.size) loadCatalogue().catch(console.error);
        applyFilters(route.value.params);
    } else {
        fetchAttractions();
    }
    if (route.value.anchor) document.getElementById(route.value.anchor)?.scrollIntoView();
    accountReady.value = loadAccount();
});

onBeforeUnmount(() => {
    window.removeEventListener('hashchange', syncRoute);
    searchController?.abort();
});
</script>

<template>
    <el-container direction="vertical">
        <el-header class="site-header" height="auto">
            <div class="brand">
                <span class="brand-icon">澳</span>
                <div>
                    <h2>澳門漫遊</h2>
                    <small>MACAO CULTURAL GUIDE</small>
                </div>
            </div>
            <el-menu
                :default-active="activePage"
                mode="horizontal"
                :ellipsis="false"
                :style="activePage === 'guide' || route.tour ? { flexWrap: 'wrap', height: 'auto' } : null"
                class="site-nav"
                @select="selectPage"
            >
                <el-menu-item index="home">首页</el-menu-item>
                <el-menu-item index="attractions">景点探索</el-menu-item>
                <el-menu-item index="discovery">美食与文创</el-menu-item>
                <el-menu-item index="bookmarks">我的收藏</el-menu-item>
                <el-menu-item index="planner">行程规划</el-menu-item>
                <el-menu-item index="guide">AI 智能导览</el-menu-item>
            </el-menu>
            <el-space wrap>
                <el-text v-if="accountError" type="danger">登录状态获取失败</el-text>
                <template v-else-if="account?.authenticated">
                    <span>你好，{{ account.account }}</span>
                    <el-link
                        v-if="account.staff"
                        href="/admin/"
                        target="_blank"
                        rel="noopener noreferrer"
                        >管理后台</el-link
                    >
                    <form method="post" action="/accounts/logout/">
                        <input type="hidden" name="csrfmiddlewaretoken" :value="csrfToken" />
                        <el-button native-type="submit">退出登录</el-button>
                    </form>
                </template>
                <template v-else-if="account">
                    <el-link :href="loginUrl" @click="rememberGuestQuestion">登录</el-link>
                    <el-link :href="accountUrl('register', hash)" @click="rememberGuestQuestion">注册</el-link>
                </template>
                <el-text v-else type="info">正在检查登录状态...</el-text>
            </el-space>
        </el-header>

        <el-main class="site-main" tabindex="-1">
            <section v-if="!['home', 'attractions', 'guide'].includes(activePage)" class="hero">
                <p class="eyebrow">DISCOVER MACAO</p>
                <h1 v-if="activePage === 'discovery'">从街头味道到澳门手信。</h1>
                <h1 v-else-if="activePage === 'planner'">规划属于你的澳门漫步。</h1>
                <h1 v-else>收藏你的澳门记忆。</h1>
                <p v-if="activePage === 'discovery'">
                    从街头美食到特色手信，发现澳门独特的本地生活与城市风味。
                </p>
                <p v-else-if="activePage === 'planner'">
                    根据你的兴趣与时间预算，生成个性化的澳门步行行程。
                </p>
                <p v-else>查看和管理你收藏的景点、美食与澳门手信。</p>
            </section>

            <HomePage
                v-if="activePage === 'home'"
                :attractions="allAttractions"
                :selected-tour="route.tour"
                :themes="themes"
                :regions="regions"
                @navigate="navigate"
                @ask-guide="askGuide"
                @open-place="openAttractionDetails"
                @explore-theme="exploreTheme"
                @explore-region="exploreRegion"
            />
            <section
                v-else-if="activePage === 'attractions'"
                class="attraction-page"
                aria-labelledby="attraction-title"
            >
                <header class="attraction-masthead">
                    <div class="attraction-intro">
                        <div class="attraction-kicker">
                            <button type="button" @click="navigate('home')">首页</button>
                            / SIGHTSEEING
                        </div>
                        <h1 id="attraction-title">{{ attractionMasthead.title }}</h1>
                        <p>从世界遗产到街巷小景，按主题和地区找想去的地方。</p>
                        <el-button @click="mapArea?.scrollIntoView()">查看地图 ↓</el-button>
                    </div>
                    <div v-if="attractionMasthead.image" class="attraction-cover">
                        <img :src="attractionMasthead.image" alt="" />
                    </div>
                </header>

                <div class="attraction-layout">
                    <div>
                        <el-form class="attraction-filters" label-position="top" @submit.prevent="loadAttractions">
                            <el-input
                                v-model="keyword"
                                class="attraction-search"
                                type="search"
                                aria-label="搜索景点"
                                placeholder="搜索名称、英文名或地址…"
                                clearable
                            >
                                <template #prefix><span aria-hidden="true">⌕</span></template>
                            </el-input>
                            <el-form-item label="区域">
                                <el-select v-model="region" :empty-values="[null, undefined]">
                                    <el-option
                                        v-for="item in regions"
                                        :key="item.value"
                                        :label="item.label"
                                        :value="item.value"
                                    />
                                </el-select>
                            </el-form-item>
                            <el-form-item label="分类">
                                <el-select v-model="category" :empty-values="[null, undefined]">
                                    <el-option
                                        v-for="item in categories"
                                        :key="item.value"
                                        :label="item.label"
                                        :value="item.value"
                                    />
                                </el-select>
                            </el-form-item>
                            <el-form-item class="attraction-theme" label="观光主题">
                                <el-select v-model="theme" :empty-values="[null, undefined]">
                                    <el-option
                                        v-for="item in themes"
                                        :key="item.value"
                                        :label="item.label"
                                        :value="item.value"
                                    />
                                </el-select>
                            </el-form-item>
                            <div class="attraction-submit">
                                <el-checkbox v-model="lessKnownOnly">只看小众景点</el-checkbox>
                                <el-button type="primary" native-type="submit" :loading="loading">搜索</el-button>
                                <el-button :disabled="loading" @click="resetFilters">重置</el-button>
                            </div>
                        </el-form>

                        <div class="attraction-count">
                            <span role="status">共 {{ attractions.length }} 个景点</span>
                            <el-link v-if="exportUrl && !loading && !error" :href="exportUrl" type="primary">
                                导出当前结果 ↓
                            </el-link>
                        </div>
                        <el-alert v-if="error" :title="error" type="error" :closable="false" show-icon />
                        <div
                            v-else
                            v-loading="loading"
                            element-loading-text="正在加载景点..."
                            class="loading-region"
                        >
                            <div
                                v-if="attractions.length"
                                :key="appliedQuery"
                                ref="resultList"
                                class="attraction-results"
                                role="region"
                                aria-label="景点列表"
                                tabindex="0"
                            >
                                <article
                                    v-for="place in attractions"
                                    :key="place.id"
                                    class="attraction-result"
                                    :class="{ 'is-selected': selectedId === place.id }"
                                >
                                    <div class="attraction-thumbnail">
                                        <img v-if="place.image_url" :src="place.image_url" :alt="place.name" loading="lazy" />
                                        <span v-else>暂无图片</span>
                                    </div>
                                    <div class="attraction-copy">
                                        <p class="attraction-label">
                                            {{ place.region_label }} · {{ place.category_label }}
                                            <template v-for="topic in place.sight_topics" :key="topic.id">
                                                · {{ topic.name }}
                                            </template>
                                            <span v-if="place.less_known">小众景点</span>
                                        </p>
                                        <h3>{{ place.name }}</h3>
                                        <p class="attraction-summary">{{ place.summary }}</p>
                                        <div class="attraction-actions">
                                            <el-button @click="openAttractionDetails(place)">查看详情</el-button>
                                            <el-button
                                                link
                                                type="primary"
                                                :aria-pressed="selectedId === place.id"
                                                @click="locateOnMap(place.id)"
                                            >地图定位</el-button>
                                        </div>
                                    </div>
                                </article>
                            </div>
                            <el-empty v-else-if="!loading" description="暂时没有找到景点，请调整搜索条件。" />
                        </div>
                    </div>

                    <section ref="mapArea" class="attraction-map" aria-labelledby="attraction-map-title">
                        <header>
                            <div>
                                <p class="attraction-kicker">MACAO MAP</p>
                                <h2 id="attraction-map-title">地图探索</h2>
                            </div>
                            <a
                                href="https://www.openstreetmap.org/copyright"
                                target="_blank"
                                rel="noopener noreferrer"
                            >© OpenStreetMap contributors</a>
                        </header>
                        <AttractionMap
                            :regions="regions"
                            :region="route.params.get('region') || ''"
                            @change-region="changeMapRegion"
                            :places="attractions"
                            :selected-id="selectedId"
                            @select="selectFromMap"
                        />
                        <div v-if="selectedPlace" class="attraction-selection" aria-live="polite">
                            <img v-if="selectedPlace.image_url" :src="selectedPlace.image_url" alt="" />
                            <div>
                                <strong>{{ selectedPlace.name }}</strong>
                                <p>{{ selectedPlace.address }}</p>
                                <div class="attraction-actions">
                                    <el-button @click="openAttractionDetails(selectedPlace)">查看详情</el-button>
                                    <el-link
                                        :href="selectedPlace.navigation_url"
                                        target="_blank"
                                        rel="noopener noreferrer"
                                        type="primary"
                                    >Google Maps 步行导航 ↗</el-link>
                                    <el-button link @click="selectedId = null">取消选择</el-button>
                                </div>
                            </div>
                        </div>
                    </section>
                </div>
            </section>
            <LocalListings
                v-else-if="activePage === 'discovery'"
                :login-url="loginUrl"
                :kind="route.kind"
                @change-kind="navigate($event === 'product' ? 'discovery/craft' : 'discovery')"
                :attractions="allAttractions"
                :account="account"
                :account-ready="accountReady"
            />
            <GuidePanel
                v-else-if="activePage === 'guide'"
                v-model:draft="guideDraft"
                :login-url="loginUrl"
                :account="account"
                @login="rememberGuestQuestion"
            />
            <MyBookmarks v-else-if="activePage === 'bookmarks'" :login-url="loginUrl" />
            <KeepAlive>
                <ItineraryPlanner
                    v-if="activePage === 'planner'"
                    :ai-mode="route.ai"
                    :login-url="loginUrl"
                    :categories="categories"
                    @ask-guide="askGuide"
                    :account="account"
                />
            </KeepAlive>
        </el-main>

        <el-dialog v-model="detailVisible" :title="detailPlace?.name" width="min(640px, 92vw)" destroy-on-close>
            <template v-if="detailPlace">
                <AttractionGallery v-if="detailPlace.image_url" :key="detailPlace.id" :place="detailPlace" />
                <p v-if="detailPlace.name_en">
                    <el-text type="info">{{ detailPlace.name_en }}</el-text>
                </p>
                <p>{{ detailPlace.summary }}</p>
                <p v-if="detailPlace.history">{{ detailPlace.history }}</p>
                <el-space wrap>
                    <el-tag v-for="tag in detailPlace.tag_labels" :key="tag">{{ tag }}</el-tag>
                </el-space>
                <el-divider />
                <el-descriptions :column="1">
                    <el-descriptions-item label="地址">{{
                        detailPlace.address
                    }}</el-descriptions-item>
                    <el-descriptions-item label="开放时间">{{
                        detailPlace.hours
                    }}</el-descriptions-item>
                    <el-descriptions-item label="门票">{{
                        detailPlace.admission
                    }}</el-descriptions-item>
                    <el-descriptions-item label="建议停留"
                        >{{ detailPlace.visit_minutes }} 分钟</el-descriptions-item
                    >
                </el-descriptions>
                <el-space wrap>
                    <el-link
                        :href="detailPlace.navigation_url"
                        target="_blank"
                        rel="noopener noreferrer"
                        >Google Maps 步行导航 ↗</el-link
                    >
                    <el-link
                        v-if="/^https?:\/\//i.test(detailPlace.source_url)"
                        :href="detailPlace.source_url"
                        target="_blank"
                        rel="noopener noreferrer"
                    >官方景点资料 ↗</el-link>
                    <el-button type="primary" @click="askGuide(attractionQuestion(detailPlace))">
                        问 AI 导览
                    </el-button>
                </el-space>
            </template>
        </el-dialog>
        <el-footer class="site-footer">澳門漫遊 · MACAO CULTURAL GUIDE</el-footer>
    </el-container>
</template>
