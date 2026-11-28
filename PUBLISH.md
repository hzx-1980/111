# 发布指南（PUBLISH.md）

本资料库是**纯静态站点**：只有 HTML / Markdown / JSON，无后端、无数据库、无 JavaScript 依赖。

## 方案一：GitHub Pages（推荐，永久免费）

**手机或电脑都能做，约 5 分钟。**

1. 打开 https://github.com/new 新建仓库
   - 仓库名任意，例如 `svs-agent-archive`
   - 可见性选 **Public**（Pages 免费版要求公开）
   - 不要勾选 "Add a README"
2. 进入新仓库 → **Add file → Upload files**
3. 把 `chatgpt_public_archive` 目录里的**全部内容**拖进去（注意：要上传目录里的内容，不是目录本身）
   - 手机端：先把 zip 传到手机，解压后逐层上传；或在 GitHub 网页端用 "Upload files" 选择文件
4. 点 **Commit changes**
5. 进入仓库 **Settings → Pages**
   - Source 选 **Deploy from a branch**
   - Branch 选 **main**，目录选 **/(root)**
   - 点 **Save**
6. 等待 1–2 分钟，页面会显示站点地址，形如：
   `https://<你的用户名>.github.io/svs-agent-archive/`

**验证**：打开 `<站点地址>/AI_CONTEXT.md`，能直接看到纯文本即成功。

## 方案二：Cloudflare Pages（免费，较快）

1. https://dash.cloudflare.com → Workers & Pages → Create → Pages → Upload assets
2. 把整个目录拖进去 → Deploy
3. 得到 `https://xxx.pages.dev` 地址

## 方案三：本地预览（不上线）

直接双击 `index.html` 用浏览器打开即可浏览。但**这种方式 ChatGPT 无法访问**。

## 上传后要交给 ChatGPT 的链接

至少要给这几个（把 `<BASE>` 换成你的站点地址）：

```
<BASE>/AI_CONTEXT.md
<BASE>/manifest.json
<BASE>/reports/音频诊断.md   （注意实际文件名）
```

最省事的做法：只给一个
```
<BASE>/AI_CONTEXT.md
```
并在提示里说「这个文件里有完整文件索引，需要细节时再按其中路径去取」。

## 注意

- 上传的是**副本**，原项目文件不受影响。
- 库内没有密钥、令牌、账号信息（已扫描确认）。
- 二进制文件（音频等）未上传，只有清单登记。