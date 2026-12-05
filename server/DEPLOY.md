# QSICK 官网 · 部署说明

线上地址：<https://www.sickcc.online/QSICK/>
文档中心：<https://www.sickcc.online/QSICK/docs>
节能模式（原简化模式）：<https://www.sickcc.online/QSICK/easy>

仓库：<https://github.com/ZY-Zone/QSICK-Web>（作为 `QSICK--QQ_NT-Bridge` 的子模块挂在 `web/`）

## 结构

```
web/                      ← 本仓库（父仓库中的子模块）
├─ index.html            首页（不含快速开始/文档区块，导航只保留「文档」入口）
├─ docs/                 文档中心（NapCat 式左栏 + 页面导航，11 个独立页面 + 索引页）
│  ├─ index.html         /QSICK/docs
│  ├─ quickstart.html    /QSICK/docs/quickstart
│  ├─ architecture.html  /QSICK/docs/architecture
│  └─ …                  每个 slug 对应一篇文档
├─ about.html            关于 / 许可证 / 免责声明
├─ easy.html             节能模式（/QSICK/easy，纯静态、无动效）
├─ 404.html              自定义 404
├─ site.webmanifest      PWA manifest
├─ robots.txt / sitemap.xml
├─ assets/
│  ├─ css/style.css      设计系统（玻璃 / 蓝白黄 / 动效，含深色模式）
│  ├─ css/easy.css       节能模式专用样式（纯静态，无动效/毛玻璃）
│  ├─ css/docs.css       文档中心独立样式（左栏 + 正文，无毛玻璃/动效）
│  ├─ js/app.js          主题、搜索、滚动揭示、计数、倾斜、终端等交互
│  ├─ js/docs.js         文档中心：主题、移动端目录、搜索过滤、代码复制
│  ├─ fonts/*.woff2      子集化字体（Outfit / Noto Sans SC / JetBrains Mono）
│  └─ img/               头像、favicon、og 分享图
├─ server/
│  ├─ serve.py           /QSICK 前缀静态服务（127.0.0.1:8790）
│  ├─ build-dist.py      生成 .dist/（仅公开文件；资源引用带内容哈希 ?v=）
│  ├─ qsick-site.service systemd 单元
│  ├─ apply_hosts.py     只改 NPS hosts.json 的路由脚本
│  └─ nps_routes.py      带停/启与回滚的完整路由脚本（备用）
├─ .fonts-src/           字体源文件（不部署、已 gitignore）
└─ .dist/                部署暂存目录（不部署、已 gitignore）
```

## 本地预览

```powershell
# 在仓库根目录（父仓库的 web/ 下）执行
$env:QSICK_SITE_ROOT = (Get-Location).Path
$env:QSICK_SITE_PORT = "8899"
python server/serve.py
# http://127.0.0.1:8899/QSICK/
```

## 部署（服务器）

服务器：`root@sickcc.online`，站点目录 `/opt/qsick-site/site`，服务 `qsick-site.service`（user `www-data`，仅监听 127.0.0.1:8790）。

1. 同步站点：

```powershell
# 1) 本地生成 .dist（只含公开文件）
python server/build-dist.py
# 2) 上传 .dist 的内容到服务器 /opt/qsick-site/site
#    （任意 sftp/scp 均可，例如本机辅助脚本：python .sshdeploy/srv.py putdir .dist /opt/qsick-site/site）
```

```bash
chown -R root:root /opt/qsick-site && chmod -R a+rX /opt/qsick-site
systemctl restart qsick-site
```

> `build-dist.py` 会把 `.dist` 里 HTML / CSS 的资源引用改写为 `assets/…?v=<内容哈希>`（包括 `/QSICK/assets/…` 与 `../assets/…` 两种写法），`serve.py` 对这类请求返回 `Cache-Control: public, max-age=31536000, immutable`。所以更新站点时要**同时更新服务器上运行的那份 `serve.py` 并重启 `qsick-site`**；文档中心的路由就在 serve.py 里，不更新的话 `/QSICK/docs` 会 404。

2. 验证：

```bash
curl -s http://127.0.0.1:8790/QSICK/healthz        # {"ok": true, ...}
curl -s -H 'Host: www.sickcc.online' http://127.0.0.1/QSICK/ | head
systemctl status qsick-site --no-pager
```

## NPS 路由

`sickcc.online` 的 80/443 由本机 NPS 反向代理，域名 + Location 最长前缀匹配到本地端口。
`/QSICK` 的两条路由（`www.sickcc.online` 与 `sickcc.online`）目标为 `127.0.0.1:8790`：

```bash
# NPS 只在启动时读 hosts.json，所以顺序必须是：停 → 改 → 启
timeout 30 systemctl stop Nps
python3 /opt/qsick-site/apply_hosts.py
systemctl start Nps
```

- 既有路由不受影响：`/blog`（博客，8035）、`/cw`（8010）、`/QSICK/plugins-market`（8787）。
- 备份在 `/etc/nps/conf/hosts.json.bak-qsick-*`；若启动异常，恢复备份后 `systemctl start Nps`。
- `/QSICK`（无斜杠）会 301 到 `/QSICK/`；`/QSICK/healthz` 用于探活。
- `/QSICK/docs` 与 `/QSICK/docs/<slug>` 由 `serve.py` 映射到 `docs/index.html` 与 `docs/<slug>.html`，对外不带 `.html`；带尾斜杠会 301 去尾、`/QSICK/docs.html` 301 到 `/QSICK/docs`、未知 slug 404。`DOC_SLUGS` 在 serve.py 顶部，新增文档页时同步添加。
- `/QSICK/easy` 由 `serve.py` 直接映射到 `easy.html`（`/QSICK/easy/` 会 301 回 `/QSICK/easy`），首页右上角「节能」按钮（绿色树叶图标）指向这里；节能模式不加载 `app.js`，没有动效与毛玻璃。
- 文档中心不区分节能模式：它始终加载同一份轻量 `docs.css` / `docs.js`，只有正文与左栏，没有毛玻璃、滚动揭示与站点导航。

## 内容维护

- 改文案：首页 / 关于 / 404 直接编辑对应 HTML；文档编辑 `docs/*.html`（每页一个文件），侧栏在 `docs/*.html` 的 `<aside class="docs-side">` 里，新增页面时同步改 8 个页面的侧栏与 `serve.py` 的 `DOC_SLUGS`。
- 路径：官网页面用相对路径 `assets/…`；文档页 URL 深度是 `/QSICK/docs/<slug>`，统一用 `/QSICK/assets/…`、`/QSICK/docs/…` 这类根路径，避免相对路径在两种深度下解析不一致。
- 改样式：官网用 `assets/css/style.css`（顶部是设计 token）；文档中心用 `assets/css/docs.css`（独立 token，不加载站点样式）。
- 改交互：官网 `assets/js/app.js`（搜索索引在 `SEARCH_INDEX`，文档链接全部指向 `/QSICK/docs/...`）；文档中心 `assets/js/docs.js`。
- 改头像：替换 `assets/img/logo.png`（导航/页脚/文档左栏）、`favicon.ico`、`assets/img/favicon-32.png`、`assets/img/apple-touch-icon.png`。
- 搜索：文档页顶栏搜索框按侧栏页面标题过滤；若新增文档，记得更新 `docs.js` 的 `data-title`（生成器已写入，手工编辑时保持一致即可）。
- 字体：`assets/fonts/*.woff2` 是从 `.fonts-src/*.ttf` 子集化的结果；大段新增中文后需要重新子集化，否则新字会回退到系统字体。

## 回滚

```bash
# 恢复上一版 NPS 路由（如改坏了路由）
cp /etc/nps/conf/hosts.json.bak-qsick-<时间戳> /etc/nps/conf/hosts.json
systemctl restart Nps

# 站点本身无状态：重新上传旧 .dist 或 git 回滚 website/ 后覆盖即可
```
