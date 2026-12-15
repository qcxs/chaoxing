import { defineConfig } from 'vitepress'

// 官方站点与仓库地址：全站硬编码，避免 fork / 镜像站点在搜索里被误认为官方
const SITE_URL = 'https://qcxs.github.io/chaoxing/'
const REPO_URL = 'https://github.com/qcxs/chaoxing'
const SITE_NAME = '超星学习通修改教程'
const SITE_DESC = '超星学习通修改教程：脱壳重打包、免重打包 hooks（StudyHooks）、去除广告与更新、网页调试、App JS 注入，附 UA / 签名 / SSO 原理、排错与 AI 参考。'

export default defineConfig({
    title: SITE_NAME,
    description: SITE_DESC,
    lang: 'zh-CN',
    base: '/chaoxing/',
    lastUpdated: true,
    sitemap: {
        hostname: SITE_URL
    },

    themeConfig: {
        logo: false,

        nav: [
            { text: '首页', link: '/' },
            { text: '备份与恢复', link: '/backup-restore' },
            { text: '修改教程', link: '/guide/unpack-repair' },
            { text: '原理与协议', link: '/guide/user-agent' },
            { text: '正向实践', link: '/forward' },
            { text: 'Hooks 模块', link: '/study-hooks' },
            { text: 'App JS', link: '/app-js-guide' },
            { text: '排错', link: '/faq' },
            { text: '脚本', link: '/tools' },
        ],

        sidebar: [
            { text: '首页', link: '/' },
            {
                text: '备份与恢复',
                link: '/backup-restore'
            },
            {
                text: '修改教程',
                collapsed: false,
                items: [
                    {
                        text: '脱壳修复',
                        collapsed: false,
                        items: [
                            { text: '重打包修复（6.7.4 / 7.0.6）', link: '/guide/unpack-repair' },
                            { text: '手动流程（6.7.2 存档）', link: '/guide/unpack-repair-manual' },
                            { text: 'AI 参考（机器可读）', link: '/ai/repack' }
                        ]
                    },
                    { text: '章节视频快进、倍速', link: '/guide/video-speedup' },
                    {
                        text: '多端登录',
                        collapsed: true,
                        items: [
                            { text: '不理会下线', link: '/guide/ignore-kickoff' },
                            { text: '不挤别人下线（代价：私聊）', link: '/guide/prevent-kick-others' }
                        ]
                    },
                    {
                        text: '考试链路',
                        collapsed: false,
                        items: [
                            { text: '进考试：三道门与环境异常', link: '/guide/exam-enter' },
                            { text: '「使用学习通输入法」提示', link: '/guide/exam-input-method' },
                            { text: '解除「只能录入不能粘贴」', link: '/guide/exam-paste' },
                            { text: '考试脱控（切屏 / 抓拍）', link: '/guide/exam-control' }
                        ]
                    },
                    { text: '一机多签', link: '/guide/multi-device-sign' },
                    { text: '去除开屏广告', link: '/guide/remove-splash-ad' },
                    { text: '去除更新', link: '/guide/remove-update' },
                    { text: '默认我学的课', link: '/guide/default-student-courses' },
                    {
                        text: '转交战场',
                        collapsed: true,
                        items: [
                            { text: '添加自定义js', link: '/guide/inject-custom-js' },
                            { text: '默认开启网页调试', link: '/guide/enable-web-debug' }
                        ]
                    }
                ]
            },
            {
                text: '原理与协议',
                collapsed: false,
                items: [
                    { text: 'UA 生成规则', link: '/guide/user-agent' },
                    { text: '签名链（paramToken / signToken）', link: '/guide/sign-chain' },
                    { text: '桥协议与指令全集', link: '/guide/bridge-notifications' },
                    { text: '加固与注入检测', link: '/guide/anti-injection' },
                    { text: '版本差异对照', link: '/guide/version-matrix' },
                    { text: 'AI 参考（协议 / 算法）', link: '/ai/protocol' }
                ]
            },
            {
                text: '正向实践：自建客户端',
                link: '/forward'
            },
            {
                text: '免重打包 Hook：StudyHooks',
                collapsed: false,
                items: [
                    { text: '总览与使用', link: '/study-hooks' },
                    { text: '设计原理：自适应与注入', link: '/study-hooks-design' },
                    { text: '功能实现与边界', link: '/study-hooks-features' }
                ]
            },
            {
                text: 'App JS 使用教程',
                link: '/app-js-guide'
            },
            {
                text: '排错 FAQ',
                link: '/faq'
            },
            {
                text: '脚本与工具',
                link: '/tools'
            },
            {
                text: '写在最后',
                link: '/closing'
            }
        ],

        prevNext: true,
        docFooter: {
            prev: '上一篇',
            next: '下一篇'
        },

        socialLinks: [
            { icon: 'github', link: 'https://github.com/qcxs/chaoxing' }
        ],

        footer: {
            message: '仅供学习参考，请勿用于违法用途 · 官方仓库：<a href="https://github.com/qcxs/chaoxing" rel="noopener">qcxs/chaoxing</a>',
            copyright: 'MIT License'
        },

        search: {
            provider: 'local'
        },

        outline: {
            level: [2, 3]
        },

        lastUpdatedText: '最后更新'
    },

    head: [
        ['meta', { name: 'theme-color', content: '#3eaf7c' }],
        ['meta', { name: 'author', content: 'qcxs' }],
        ['meta', {
            name: 'keywords',
            content: '学习通,超星学习通,学习通修改,学习通脱壳,学习通重打包,学习通去广告,APK修改,网页调试,app.js,逆向教程,LSPosed,hook,免重打包'
        }],
        ['meta', { property: 'og:site_name', content: SITE_NAME }],
        ['meta', { property: 'og:type', content: 'website' }],
        ['script', { type: 'application/ld+json' }, JSON.stringify({
            '@context': 'https://schema.org',
            '@type': 'WebSite',
            name: SITE_NAME,
            description: SITE_DESC,
            url: SITE_URL,
            inLanguage: 'zh-CN',
            author: { '@type': 'Person', name: 'qcxs', url: REPO_URL },
            sameAs: [REPO_URL]
        })]
    ],

    transformHead({ pageData }) {
        const rel = pageData.relativePath
            .replace(/index\.md$/, '')
            .replace(/\.md$/, '.html')
        const url = new URL(rel, SITE_URL).href
        const desc = pageData.frontmatter.description || SITE_DESC
        return [
            ['link', { rel: 'canonical', href: url }],
            ['meta', { property: 'og:url', content: url }],
            ['meta', { property: 'og:title', content: pageData.title || SITE_NAME }],
            ['meta', { property: 'og:description', content: desc }],
            ['meta', { property: 'og:locale', content: 'zh_CN' }]
        ]
    }

})