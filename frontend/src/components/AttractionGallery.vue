<script setup>
import { computed, ref } from 'vue';

const props = defineProps({ place: { type: Object, required: true } });
const index = ref(0);
// 本地署名表和景点图片随数据集提供，未导入时仍能构建。
const localCredits = import.meta.glob('../placePhotoCredits.json', { eager: true, import: 'default' })['../placePhotoCredits.json'];
const photoCredits = {
    ruins: { name: 'Kent Wong · CC0', url: 'https://commons.wikimedia.org/wiki/File:Ruins_of_Saint_Paul_in_Macau.jpg' },
    'ruins-detail': { name: 'NaidNdeso · CC BY-SA 3.0', url: 'https://commons.wikimedia.org/wiki/File:Ruin_St_Paul_Church_Macau.jpg' },
    senado: { name: 'Georgio · CC BY-SA 3.0', url: 'https://commons.wikimedia.org/wiki/File:Senado_Square_Macao.jpg' },
    'senado-detail': { name: '(WT/de) Thorsten · CC BY-SA 3.0', url: 'https://commons.wikimedia.org/wiki/File:Macau_-_Largo_do_Senado.jpg' },
    ama: { name: 'WiNG · CC BY 3.0', url: 'https://commons.wikimedia.org/wiki/File:A_Ma_Temple_200907.jpg' },
    'ama-detail': { name: 'Bahnfrend · CC BY-SA 4.0', url: 'https://commons.wikimedia.org/wiki/File:A-Ma_Temple,_2023_(01).jpg' },
    taipa: { name: 'Chong Fat · CC BY-SA 3.0', url: 'https://commons.wikimedia.org/wiki/File:MAC_CasasMuseuDaTaipa.JPG' },
    ...localCredits,
    'taipa-detail': { name: 'SH6188 · CC BY-SA 4.0', url: 'https://commons.wikimedia.org/wiki/File:Taipa_Houses%E2%80%93Museum_1.jpg' },
};
const photos = computed(() => [props.place.image_url, props.place.detail_image_url].filter(Boolean));
const credit = computed(() => {
    const filename = photos.value[index.value]?.split('/').pop();
    return photoCredits[filename?.replace(/\.[^.]+$/, '')];
});
</script>

<template>
    <figure class="attraction-gallery">
        <el-image
            :src="photos[index]"
            :alt="place.name + ' · ' + (index + 1)"
            :preview-src-list="photos"
            :initial-index="index"
            preview-teleported
            fit="cover"
            class="detail-image"
            @switch="index = $event"
        />
        <figcaption>
            <div v-if="photos.length > 1" class="photo-switch" role="group" aria-label="切换景点照片">
                <button v-for="(photo, n) in photos" :key="photo" type="button"
                    :aria-pressed="n === index" :aria-label="'第 ' + (n + 1) + ' 张照片'" @click="index = n">
                    <img :src="photo" alt="" />
                </button>
            </div>
            <a v-if="credit" :href="credit.url" target="_blank" rel="noopener noreferrer">
                照片来源 · {{ credit.name }} ↗
            </a>
            <a :href="photos[index]" target="_blank" rel="noopener noreferrer">查看大图 ↗</a>
        </figcaption>
    </figure>
</template>

<style scoped>
.attraction-gallery {
    margin: 0;
}
figcaption, .photo-switch {
    display: flex;
    align-items: center;
    flex-wrap: wrap;
    gap: 8px;
}
figcaption {
    margin-top: 10px;
    justify-content: space-between;
    font-size: .78rem;
}
figcaption a {
    color: var(--green);
    text-underline-offset: 3px;
}
.photo-switch button {
    padding: 2px;
    background: none;
    border: 2px solid transparent;
    border-radius: 7px;
    cursor: pointer;
}
.photo-switch button[aria-pressed="true"] {
    border-color: var(--green);
}
.photo-switch img {
    display: block;
    width: 52px;
    height: 36px;
    object-fit: cover;
    border-radius: 4px;
}
</style>
