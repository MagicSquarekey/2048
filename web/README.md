# 2048 网页版 / 2048 Web Edition

## 中文

这是 2048 桌面版的网页移植，采用原生 HTML/CSS/JavaScript 单文件实现，无需构建、无外部依赖。

本地打开：直接双击 `web/index.html` 即可开始游戏（`file://` 下同样可玩，存档在不可用时会自动回退到内存）。

本地服务器（可选）：

```bash
python -m http.server 8765 --directory web
```

然后访问 <http://localhost:8765/>。

部署到 GitHub Pages：仓库已包含 `.github/workflows/pages.yml`，推送到 `main` 后会自动把 `web/` 发布到 GitHub Pages。**首次使用前**请先在仓库 Settings → Pages 中把 Source 设为 **GitHub Actions**（工作流无法用默认令牌自动开启 Pages）。发布后访问 `https://<用户名>.github.io/<仓库名>/`。也可以不使用工作流，手动选择 `main` 分支的 `/web` 目录作为发布源。

## English

A web port of the 2048 desktop game, built as a single self-contained HTML file with native HTML/CSS/JavaScript. No build step and no external dependencies.

Open locally: double-click `web/index.html`. It works over `file://` too, and falls back to in-memory storage when `localStorage` is unavailable.

Optional local server:

```bash
python -m http.server 8765 --directory web
```

Then open <http://localhost:8765/>.

Deploy to GitHub Pages: the repository includes `.github/workflows/pages.yml`, which publishes the `web/` folder automatically after pushes to `main`. **Before the first deploy**, set Settings → Pages source to **GitHub Actions** (the workflow cannot enable Pages with the default token). The game will be available at `https://<user>.github.io/<repo>/`. Alternatively, deploy manually by choosing the `main` branch and the `/web` folder as the source.
