// Walking routes curated for this catalogue. Slugs match the site attraction records.
export const tourRoutes = [
    {
        id: 'central-heritage',
        name: '从妈阁走到大三巴',
        area: '澳门半岛',
        photo: 'ruins',
        theme: '历史城区',
        duration: '约 2.5 小时',
        note: '从庙宇和老宅走向广场、石阶与教堂遗址。',
        description:
            '以妈阁的海洋信仰为起点，穿过旧城住宅区，再到今天依然热闹的市中心。四站适合第一次来澳门、想把建筑和街区连起来看的人。',
        tip: '大三巴一段有石阶，旧城部分街道为斜坡。遇上雨天可以放慢脚步，并预留进场排队的时间。',
        stops: [
            {
                slug: 'a-ma-temple',
                name: '妈阁庙',
                note: '从妈阁前地看庙宇沿山排开的层次，再留意建筑里的海洋信仰线索。',
            },
            {
                slug: 'mandarins-house',
                name: '郑家大屋',
                note: '在住宅的门窗、庭院和砖墙之间，找一找中式格局与西式细节。',
            },
            {
                slug: 'senado-square',
                name: '议事亭前地',
                note: '走到波浪形石砖铺地的广场。若想休息，可以在这里安排茶歇。',
            },
            {
                slug: 'ruins-of-st-pauls',
                name: '大三巴牌坊',
                note: '从阶梯下方观察立面的全貌，再走近看石雕的图案。',
            },
        ],
    },
    {
        id: 'guia-garden',
        name: '卢廉若园林与东望洋',
        area: '澳门半岛',
        photo: 'guia-fortress',
        theme: '园林与山景',
        duration: '约 1.5–2 小时',
        note: '先逛中式园林，再登山看灯塔与半岛轮廓。',
        description:
            '从卢廉若公园的曲桥和池塘出发，再转去东望洋山。适合愿意步行上坡、想在一趟行程里同时看园林和山顶景色的人。',
        tip: '上山有坡度，建议穿适合步行的鞋。天气变化时可以把山顶留作弹性安排。',
        stops: [
            {
                slug: 'lou-lim-ioc-garden',
                name: '卢廉若公园',
                note: '沿池塘绕一小圈，从不同角度观察曲桥和亭榭，也可在这里稍作休息。',
            },
            {
                slug: 'guia-fortress',
                name: '东望洋炮台与灯塔',
                note: '沿山路走到炮台一带，比较城墙、圣堂和灯塔三种建筑的用途。',
            },
        ],
    },
    {
        id: 'taipa-old-town',
        name: '氹仔旧城慢走',
        area: '氹仔',
        photo: 'taipa',
        theme: '旧街与工业记忆',
        duration: '约 2 小时',
        note: '沿着官也街、炮竹厂旧址和葡式住宅群走一圈。',
        description:
            '把一条小吃街、一处工业遗址和一组葡式住宅串成短线。适合用半天时间，步行看氹仔旧城的几种日常面貌。',
        tip: '想边走边吃，可以在第一站多留一点时间。参观场馆前请查看景点详情中的开放信息。',
        stops: [
            {
                slug: 'rua-do-cunha',
                name: '官也街',
                note: '从旧城街市出发，先认好沿途小吃和手信，再钻进旁边的街巷。',
            },
            {
                slug: 'iec-long',
                name: '益隆炮竹厂旧址',
                note: '留意旧厂如何利用水道和分散的厂房，把工艺与场地联系起来看。',
            },
            {
                slug: 'taipa-houses',
                name: '龙环葡韵',
                note: '最后沿海边马路散步，看成排住宅的颜色、门廊和窗框。',
            },
        ],
    },
    {
        id: 'coloane-village',
        name: '路环村海边散步',
        area: '路环',
        photo: 'st-francis-xavier-coloane',
        theme: '海边与村落',
        duration: '约 1 小时',
        note: '从旧码头沿着水边走，经过小庙和教堂前地。',
        description:
            '在路环村选一段适合慢走的路线。先看旧码头与水岸，再走进村里的巷道和广场，把时间留给停留和看风景。',
        tip: '这条路线以户外步行为主。沿水边时注意路面和天气，入内参观前先看现场告示。',
        stops: [
            {
                slug: 'coloane-pier',
                name: '路环码头',
                mapQuery: '路环码头 澳门',
                address: '路环码头一带',
                minutes: 10,
                note: '从码头边看水岸与对岸，再沿村边走向旧街。',
            },
            {
                slug: 'sam-seng-temple-in-coloane',
                name: '路环三圣宫',
                mapQuery: '路环三圣宫 金花庙 澳门',
                address: '路环村内',
                minutes: 10,
                note: '经过这间小庙时，可以留意门前对联和街巷的尺度。',
            },
            {
                slug: 'st-francis-xavier-coloane',
                name: '路环圣方济各圣堂',
                note: '在圣堂前的广场停一停，从铺地和建筑颜色感受村落空间。',
            },
        ],
    },
];
