// import vue from '@vitejs/plugin-vue'
// import { defineConfig } from 'vite'

// // https://vite.dev/config/
// export default defineConfig({
//   plugins: [vue()],
// })


import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'

export default defineConfig({
    plugins: [vue()],

    server: {
        host: '127.0.0.1',
        port: 5173,

        // 保留浏览器的 Host，让 Django 在同一来源校验登录和表单请求。
        proxy: {
            '^/(api|accounts|admin|static)/': {
                target: 'http://127.0.0.1:8008',
                changeOrigin: false,
            },
        },
    },
})
