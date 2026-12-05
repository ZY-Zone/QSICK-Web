# QSICK 官网

QSICK（QQNT API 导出工具）的官方网站与文档站源码。

- 线上地址：<https://www.sickcc.online/QSICK/>
- 文档中心：<https://www.sickcc.online/QSICK/docs>
- 节能模式：<https://www.sickcc.online/QSICK/easy>
- 所属项目：[ZY-Zone/QSICK--QQ_NT-Bridge](https://github.com/ZY-Zone/QSICK--QQ_NT-Bridge)
- 在父仓库中的位置：`web/`（git submodule）

## 页面

| 文件 | 说明 |
| --- | --- |
| `index.html` | 首页（毛玻璃 / 动效 / 深色模式） |
| `docs/` | 文档中心（NapCat 式左栏 + 右侧页面导航，11 个独立页面 + 索引页，`/QSICK/docs`） |
| `about.html` | 关于、许可证、免责声明 |
| `easy.html` | 节能模式（纯静态、无动效、无毛玻璃） |
| `404.html` | 自定义 404 |
| `assets/css/style.css` | 完整模式设计系统 |
| `assets/css/easy.css` | 节能模式样式 |
| `assets/css/docs.css` | 文档中心独立样式（轻量、无毛玻璃/动效） |
| `assets/js/docs.js` | 文档中心：主题、移动端目录、搜索过滤、代码复制 |
| `assets/js/app.js` | 主题、搜索、滚动揭示、移动端快捷栏等交互；首屏入场由纯 CSS 驱动，背景色块 / 光晕的漂移动画由脚本降到约 12 次/秒更新 |
| `server/` | 静态服务、systemd 单元、NPS 路由与部署说明 |

## 本地预览

```powershell
# 在仓库根目录（或父仓库 web/ 下）执行
$env:QSICK_SITE_ROOT = (Get-Location).Path
$env:QSICK_SITE_PORT = "8899"
python server/serve.py
# 打开 http://127.0.0.1:8899/QSICK/
```

## 发布

```powershell
python server/build-dist.py          # 生成 .dist/（仅公开文件）
# 将 .dist/ 内容上传到服务器 /opt/qsick-site/site 后重启 qsick-site
```

`build-dist.py` 会给资源引用加内容哈希（`assets/…?v=…`），配合 `serve.py` 让 CSS / JS / 字体命中一年期不可变缓存，回访不再逐个重新验证。**这一项需要把 `server/serve.py` 一并更新到服务器**才会生效；只上传站点文件时行为与以前一致。

完整部署、NPS 路由与维护说明见 [server/DEPLOY.md](server/DEPLOY.md)。

## 形象资源与隐藏水印

站点的 QSICK 形象来自 `assets/img/character.png`，并已在 PNG 的 `tEXt` 块中写入
**不可见**的字节级水印：

```
QSICK-Watermark: https://www.sickcc.online/QSICK/
```

图片查看器不会显示它，但用 `strings assets/img/character.png` 或解析 PNG 块都能读到。
头像、立牌与 og.png 等所有 PNG 产物都自动带同一水印。

```powershell
# 重新生成头像 / 立牌 / og.png（自动加水印）
python server/build-character-assets.py
# 单独给任意 PNG 加水印（幂等）
python server/watermark.py assets/img/character.png
```

## 说明

- 站点部署在 `www.sickcc.online/QSICK/`，所有资源使用相对路径，`serve.py` 负责 `/QSICK` 前缀与 `/QSICK/easy` 路由。
- 字体是从 `.fonts-src/` 的变量字体按页面实际用字子集化后的 woff2；大段新增中文后需重新子集化，否则新字会回退到系统字体。
- 许可证：站点展示的 QSICK 项目源码遵循仓库根目录的 `LICENSE for QSICK`（有限再分发 · 非商业）；`qsick_payload.dll` 为专有组件。
