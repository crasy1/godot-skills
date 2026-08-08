# godot-docs-search

> 把 Godot 官方文档转换成 AI 友好的 Markdown,并配套一个让 AI 编程助手「优先查本地、再查网络」的 Skill。

## 这是什么

本项目由三部分组成:

| 部分 | 作用 |
|---|---|
| `rst_to_md.py` | 转换脚本,把 Godot 官方 Sphinx/RST 文档转成结构清晰、易于 AI 理解的 Markdown |
| `references/godot-docs/` | 转换产物,可离线搜索的文档库(约 **1582** 篇 + `index.md`) |
| `SKILL.md` | 配套 Skill 定义,告诉 AI 何时、如何查询这份本地文档 |

**核心目标**:让 AI 在回答 Godot 问题时,先查这份本地文档(精确、可控、不依赖网络与可能过时的训练数据),只有本地不足时才联网。

## 项目结构

```
godot-docs-search/
├── SKILL.md                 # Skill 定义:何时触发、查询工作流
├── rst_to_md.py             # RST → Markdown 转换脚本
├── README.md
└── references/
    └── godot-docs/          # 转换产物(不要手改,会被覆盖)
        ├── index.md         # 全文档导航索引(中文注释)
        ├── classes/         # 类 API 参考(~1079)
        ├── tutorials/       # 主题教程(~398)
        ├── getting_started/ # 入门(~33)
        ├── engine_details/  # 引擎细节(~65)
        └── about/           # 关于(~7)
```

## 特性

- **离线本地优先**:AI 查询无需联网,结果可引用、可追溯。
- **高质量 RST → MD 转换**(基于 `docutils`,无需 pandoc):
  - 正确解析 grid table、不规则缩进、嵌套指令;
  - `.. tabs::` / `code-tab` 的所有语言变体全部展开;
  - `:ref:` / `:doc:` / `:abbr:` / `:class:` 等角色清理为纯文本或相对链接;
  - 每篇文档顶部带 YAML frontmatter(`source` / `title`),便于精确检索。
- **自动生成导航索引**:`index.md` 按目录分组、带中文说明与篇数统计。
- **配套 Skill**:定义「按问题类型分流」的高效查询工作流(类直读 / 索引导航 / 模糊检索)。

## 环境要求

- Python 3.8+
- `docutils`(`pip install docutils`)
- (查询阶段推荐)[ripgrep](https://github.com/BurntSushi/ripgrep)

## 生成 / 更新文档库

### 1. 获取 Godot 文档源

```bash
git clone https://github.com/godotengine/godot-docs.git
```

源仓库根目录需包含 `conf.py`。切换到目标版本对应的分支或 tag(如 `master` 为最新)即决定生成文档的版本。

### 2. 安装依赖

```bash
pip install docutils
```

### 3. 运行转换

```bash
python rst_to_md.py \
  --input  /path/to/godot-docs \
  --output ./references/godot-docs
```

> Windows 上 `python` 若不可用,改用 `py rst_to_md.py ...`。

转换完成后,`references/godot-docs/` 下会生成全部 `.md` 与 `index.md`。

### 命令行参数

| 参数 | 默认值 | 说明 |
|---|---|---|
| `--input` | `D:\VSCodeProjects\godot-docs` | godot-docs 源仓库根目录(必须含 `conf.py`) |
| `--output` | `...\godot-docs-search\references\godot-docs` | Markdown 输出根目录 |
| `--dirs` | `about,classes,engine_details,getting_started,tutorials` | 要转换的文档目录,逗号分隔 |
| `--limit` | `0`(全部) | 仅转换前 N 篇,调试用 |

## 作为 Skill 使用

1. 把整个 `godot-docs-search/` 文件夹放到 AI 助手的 Skill 目录下。
2. 当任务涉及 Godot 知识时,AI 会按 `SKILL.md` 中的工作流优先查询本地文档。
3. 简要工作流(详见 `SKILL.md`):

| 问题类型 | 做法 |
|---|---|
| 查某类 / 节点的 API | 直接打开 `classes/class_<小写类名>.md`(如 `CharacterBody2D` → `class_characterbody2d.md`) |
| 查概念 / 做法 | 先在 `index.md` 搜关键词定位文件,再读内容 |
| 模糊 / 不确定词 | `rg -il "<词>" references/godot-docs` 列出文件,再针对性读 |
| 本地不足 | 才联网,并先说明 |

## 维护须知

- **不要手改 `references/godot-docs/` 下的文件** —— 重新运行 `rst_to_md.py` 会覆盖它们。
- **升级 Godot 文档版本**:更新 `godot-docs` 源仓库(切分支 / `git pull`)→ 重跑脚本。
- **可移植性**:Skill 是独立文件夹,迁移时保持 `SKILL.md` + `rst_to_md.py` + `references/godot-docs/` 在一起。

## 许可

- 转换产物 `references/godot-docs/` 源自 [godot-docs](https://github.com/godotengine/godot-docs),遵循其原始许可证(MIT),版权归 Godot 文档贡献者所有。
- `rst_to_md.py` 与 `SKILL.md` 为本项目原创。
