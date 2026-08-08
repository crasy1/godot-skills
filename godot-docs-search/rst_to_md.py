#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
将 Godot Sphinx 风味 RST 文档转换为「易于 AI 理解」的 Markdown。

仅处理指定的文档目录（默认 about / classes / engine_details / getting_started /
tutorials），相对路径与源一致，输出 .md 到目标目录。

设计要点：
- 引擎 = docutils（正确解析 grid table、不规则缩进、嵌套指令、|替换引用| 自动展开）。
- :ref:  → 仅保留可见文本。
- :abbr: → 仅保留短标记（去掉括号内的悬停说明，避免 9.8k 处噪音）。
- .. tabs:: / code-tab → 全部语言变体展开。
- 每个输出文件顶部加 YAML frontmatter（source / title）。

依赖：docutils (pip install docutils)。无 pandoc。
"""

from __future__ import annotations

import argparse
import io
import posixpath
import sys
from pathlib import Path

try:
    from docutils import nodes
    from docutils.core import publish_doctree
    from docutils.parsers.rst import Directive, directives, roles
except ImportError:  # pragma: no cover
    sys.stderr.write(
        "缺少依赖 docutils，请先安装：  pip install docutils\n"
    )
    raise SystemExit(1)


# ----------------------------------------------------------------------------
# 角色（roles）
# ----------------------------------------------------------------------------

def role_ref(name, rawtext, text, lineno, inliner, options=None, content=None):
    """``:ref:`Label<target>`` → 仅保留可见标签 Label；无 ``<>`` 则原样输出锚点名。"""
    label, sep, _tgt = text.partition("<")
    label = label.strip() if sep else text.strip()
    return [nodes.Text(label)], []


def role_doc(name, rawtext, text, lineno, inliner, options=None, content=None):
    """``:doc:`Title <path>`` → 带 docpath 的 reference，渲染时再解析为 .md 链接。"""
    label, sep, path = text.partition("<")
    label = label.strip()
    path = (path.strip().rstrip(">") if sep else label)
    ref = nodes.reference(rawtext, label or path)
    ref["docpath"] = path
    return [ref], []


def role_abbr(name, rawtext, text, lineno, inliner, options=None, content=None):
    """``:abbr:`void (No return value.)`` → 仅保留 void。"""
    short = text.split("(", 1)[0].strip() or text.strip()
    return [nodes.Text(short)], []


def role_literal_text(name, rawtext, text, lineno, inliner, options=None, content=None):
    """kbd / button / menu / ui / inspector / class / meth / attr → 行内代码样式。"""
    return [nodes.literal(rawtext, text)], []


def role_download(name, rawtext, text, lineno, inliner, options=None, content=None):
    """``:download:`text <path>`` → 链接。"""
    label, sep, path = text.partition("<")
    label = label.strip()
    path = (path.strip().rstrip(">") if sep else label)
    ref = nodes.reference(rawtext, label or path)
    ref["refuri"] = path
    return [ref], []


def register_roles() -> None:
    for r in ("ref",):
        roles.register_local_role(r, role_ref)
    roles.register_local_role("doc", role_doc)
    roles.register_local_role("abbr", role_abbr)
    for r in ("kbd", "button", "menu", "ui", "inspector", "class", "meth", "attr"):
        roles.register_local_role(r, role_literal_text)
    roles.register_local_role("download", role_download)


# ----------------------------------------------------------------------------
# 指令（directives）
# ----------------------------------------------------------------------------

class CodeBlockDirective(Directive):
    """``.. code-block:: lang`` 与 ``.. code:: lang`` → 纯 literal_block（不分词）。"""

    has_content = True
    required_arguments = 0
    optional_arguments = 1
    final_argument_whitespace = False

    def run(self):
        lang = self.arguments[0].strip() if self.arguments else ""
        code = "\n".join(self.content)
        node = nodes.literal_block(code, code)
        if lang:
            node["language"] = lang
        return [node]


class CodeTabDirective(Directive):
    """``.. code-tab:: lang [Label]`` → 纯 literal_block（标签丢弃，围栏语言已可区分）。"""

    has_content = True
    required_arguments = 1
    optional_arguments = 1
    final_argument_whitespace = False

    def run(self):
        lang = self.arguments[0].strip()
        code = "\n".join(self.content)
        node = nodes.literal_block(code, code)
        node["language"] = lang
        return [node]


class TabsDirective(Directive):
    """``.. tabs::`` / ``.. tab::`` / ``.. group-tab::`` → container，子节点展平。"""

    has_content = True
    required_arguments = 0
    optional_arguments = 0
    final_argument_whitespace = False

    def run(self):
        container = nodes.container()
        container["classes"].append("tabs")
        self.state.nested_parse(self.content, self.content_offset, container)
        return [container]


class VideoDirective(Directive):
    """``.. video:: path`` → 段落 `🎬 Video: [path](path)`。"""

    has_content = False
    required_arguments = 1
    optional_arguments = 0
    final_argument_whitespace = False
    option_spec = {
        "alt": directives.unchanged,
        "width": directives.unchanged,
        "height": directives.unchanged,
        "align": directives.unchanged,
        "autoplay": directives.flag,
        "loop": directives.flag,
        "muted": directives.flag,
        "controls": directives.flag,
    }

    def run(self):
        src = self.arguments[0].strip()
        alt = self.options.get("alt", src)
        para = nodes.paragraph()
        para += nodes.Text("🎬 Video: ")
        ref = nodes.reference(rawsource="", text=src)
        ref["refuri"] = src
        ref["alt"] = alt
        para += ref
        return [para]


class DropDirective(Directive):
    """``.. toctree::`` / ``.. highlight::`` → 丢弃。"""

    has_content = True
    required_arguments = 0
    optional_arguments = 99
    final_argument_whitespace = True

    def run(self):
        return []


def register_directives() -> None:
    directives.register_directive("code-block", CodeBlockDirective)
    directives.register_directive("code", CodeBlockDirective)  # 覆盖原生以避免 Pygments 分词
    directives.register_directive("code-tab", CodeTabDirective)
    for d in ("tabs", "tab", "group-tab"):
        directives.register_directive(d, TabsDirective)
    directives.register_directive("video", VideoDirective)
    directives.register_directive("toctree", DropDirective)
    directives.register_directive("highlight", DropDirective)


# ----------------------------------------------------------------------------
# Markdown 写出器
# ----------------------------------------------------------------------------

ADMON_LABEL = {
    "note": "Note",
    "warning": "Warning",
    "tip": "Tip",
    "seealso": "See also",
    "important": "Important",
    "attention": "Attention",
    "caution": "Caution",
    "danger": "Danger",
    "hint": "Hint",
    "error": "Error",
    "admonition": "Note",
}

_DROP_BLOCK = (
    nodes.comment,
    nodes.system_message,
    nodes.target,
    nodes.substitution_definition,
    nodes.docinfo,
    nodes.topic,
    nodes.meta,
    nodes.pending,
    nodes.header,
    nodes.footer,
    nodes.decoration,
    nodes.transition,
    nodes.footnote,
    nodes.citation,
)


class MarkdownWriter:
    """把 docutils doctree 递归翻译为 Markdown。"""

    def __init__(self, source_relpath: str, all_paths: set[str]):
        # source_relpath：相对于仓库根的 posix 路径，如 "tutorials/2d/x.rst"
        self.source_relpath = source_relpath
        self.source_dir = posixpath.dirname(source_relpath)
        self.all_paths = all_paths
        self.title = ""

    # -- 入口 -------------------------------------------------------------
    def convert(self, doctree) -> str:
        # 在直接子节点中找首个 <title>（容忍 docinfo / field_list 排在它前面），
        # 其余节点交给块渲染（docinfo 等会被丢弃）。
        title_node = None
        rest: list = []
        for c in doctree.children:
            if title_node is None and isinstance(c, nodes.title):
                title_node = c
            else:
                rest.append(c)

        blocks: list[str] = []
        if title_node is not None:
            # 真正的文档级 <title>
            self.title = title_node.astext()
            blocks.append("# " + self._inline_str(title_node))
            base_level = 2
        else:
            # Godot 文件顶部常有 :field: / .. _label: 锚点，使 doctitle_xform 不触发，
            # 此时首个 === section 才是真正的 H1 —— 整体从 level 1 渲染。
            base_level = 1
            first_section = next(
                (c for c in rest if isinstance(c, nodes.section)), None
            )
            if first_section is not None:
                t = next(
                    (cc for cc in first_section.children if isinstance(cc, nodes.title)),
                    None,
                )
                self.title = t.astext() if t is not None else Path(self.source_relpath).stem
            else:
                self.title = Path(self.source_relpath).stem

        body = self._render_blocks(rest, level=base_level)
        if body:
            blocks.append(body)

        out = "\n\n".join(b for b in blocks if b and b.strip()).rstrip() + "\n"
        front = (
            "---\n"
            f"source: {self.source_relpath}\n"
            f"title: {self._yaml_value(self.title)}\n"
            "---\n\n"
        )
        return front + out

    # -- 块渲染 -----------------------------------------------------------
    def _render_blocks(self, children, level: int) -> str:
        parts: list[str] = []
        for child in children:
            if isinstance(child, nodes.section):
                parts.append(self._section(child, level))
                continue
            if isinstance(child, _DROP_BLOCK):
                continue
            s = self._block(child, level)
            if s is not None and s != "":
                parts.append(s)
        return "\n\n".join(p for p in parts if p and p.strip())

    def _section(self, node: nodes.section, level: int) -> str:
        parts: list[str] = []
        for child in node.children:
            if isinstance(child, nodes.title):
                parts.append("#" * min(level, 6) + " " + self._inline_str(child))
            elif isinstance(child, nodes.section):
                parts.append(self._section(child, level + 1))
            elif isinstance(child, _DROP_BLOCK):
                continue
            else:
                s = self._block(child, level)
                if s:
                    parts.append(s)
        return "\n\n".join(p for p in parts if p and p.strip())

    def _block(self, node, level: int):
        # 段落
        if isinstance(node, nodes.paragraph):
            return self._inline_str(node)
        # 代码块
        if isinstance(node, nodes.literal_block):
            lang = node.get("language") or "gdscript"
            return self._fence(node.astext(), lang)
        if isinstance(node, nodes.doctest_block):
            return self._fence(node.astext(), "python")
        # 引用 / admonition
        if isinstance(node, nodes.block_quote):
            inner = self._render_blocks(node.children, level)
            return self._blockquote(inner)
        # note/warning/tip/seealso/... 是 Admonition 基类的各子类（彼此平级），
        # 不能只 isinstance(nodes.admonition)——那只匹配 generic admonition。按类名判定。
        if type(node).__name__ in ADMON_LABEL:
            label = ADMON_LABEL[type(node).__name__]
            kids = list(node.children)
            # generic .. admonition:: 带显式标题（首个子节点是 title）
            if isinstance(node, nodes.admonition) and kids and isinstance(kids[0], nodes.title):
                label = kids[0].astext()
                kids = kids[1:]
            inner = self._render_blocks(kids, level)
            return self._admonition(inner, label)
        # 列表
        if isinstance(node, nodes.bullet_list):
            return self._list(node, level, ordered=False)
        if isinstance(node, nodes.enumerated_list):
            return self._list(node, level, ordered=True)
        # 表格
        if isinstance(node, nodes.table):
            return self._table(node)
        # 图片 / 图例
        if isinstance(node, nodes.figure):
            return self._figure(node)
        if isinstance(node, nodes.image):
            return self._image(node)
        # container（含 tabs）→ 展平
        if isinstance(node, nodes.container):
            return self._render_blocks(node.children, level)
        # 行块
        if isinstance(node, nodes.line_block):
            return "\n".join(
                self._inline_str(c) + ("  " if isinstance(c, nodes.line) else "")
                for c in node.children
                if isinstance(c, nodes.line)
            )
        # 定义列表
        if isinstance(node, nodes.definition_list):
            return self._definition_list(node, level)
        # 选项列表
        if isinstance(node, nodes.option_list):
            return self._option_list(node)
        # 字段列表（非 docinfo 内的）
        if isinstance(node, nodes.field_list):
            return self._field_list(node, level)
        # rubric / math / raw
        if isinstance(node, nodes.rubric):
            return "**" + self._inline_str(node) + "**"
        if isinstance(node, nodes.math_block):
            return "$$\n" + node.astext() + "\n$$"
        if isinstance(node, nodes.raw):
            if "html" in node.get("format", "").split():
                return node.astext()
            return self._fence(node.astext(), "")
        # 兜底：保留文本，不丢内容
        return node.astext()

    # -- 行内渲染 ---------------------------------------------------------
    def _inline_str(self, node) -> str:
        return "".join(self._inline(c) for c in node.children)

    def _inline(self, node) -> str:
        if isinstance(node, nodes.Text):
            return node.astext()
        if isinstance(node, nodes.emphasis):
            return "*" + self._inline_str(node) + "*"
        if isinstance(node, nodes.strong):
            return "**" + self._inline_str(node) + "**"
        if isinstance(node, nodes.literal):
            t = node.astext()
            return ("`` " + t + " ``") if "`" in t else ("`" + t + "`")
        if isinstance(node, nodes.subscript):
            return "<sub>" + node.astext() + "</sub>"
        if isinstance(node, nodes.superscript):
            return "<sup>" + node.astext() + "</sup>"
        if isinstance(node, nodes.title_reference):
            return "*" + node.astext() + "*"
        if isinstance(node, nodes.reference):
            docpath = node.get("docpath")
            if docpath:
                text = node.astext()
                uri = self._resolve_doc(docpath)
                return f"[{text}]({uri})" if uri else text
            text = self._inline_str(node)
            uri = node.get("refuri")
            if uri:
                return f"[{text}]({uri})"
            return text  # 内部锚点 refid → 纯文本
        if isinstance(node, nodes.image):
            return self._image(node)
        if isinstance(node, (nodes.footnote_reference, nodes.citation_reference)):
            return "[" + (node.astext() or node.get("refname", "")) + "]"
        if isinstance(node, nodes.inline):
            return node.astext()
        # 兜底
        return node.astext()

    # -- 复合结构 ---------------------------------------------------------
    def _fence(self, code: str, lang: str) -> str:
        code = code.rstrip("\n")
        return "```" + lang + "\n" + code + "\n```"

    def _blockquote(self, body: str) -> str:
        return self._prefix(body, "> ")

    def _admonition(self, body: str, label: str) -> str:
        header = f"> **{label}**\n>"
        if not body.strip():
            return header
        return header + "\n" + self._prefix(body, "> ")

    @staticmethod
    def _prefix(body: str, prefix: str) -> str:
        out = []
        for ln in body.split("\n"):
            out.append((prefix + ln) if ln.strip() else prefix.rstrip())
        return "\n".join(out)

    def _list(self, node, level: int, ordered: bool) -> str:
        start = node.get("start", 1) if ordered else 1
        items = []
        for i, item in enumerate(node.children):
            if not isinstance(item, nodes.list_item):
                continue
            marker = f"{start + i}." if ordered else "-"
            items.append(self._list_item(item, marker, level))
        return "\n".join(items)

    def _list_item(self, item, marker: str, level: int) -> str:
        body = self._render_blocks(list(item.children), level)
        if not body.strip():
            return marker
        pad = " " * (len(marker) + 1)
        lines = body.split("\n")
        out = [marker + " " + lines[0]]
        for ln in lines[1:]:
            out.append((pad + ln) if ln else "")
        return "\n".join(out)

    def _table(self, node: nodes.table) -> str:
        # 表格可能带 <title> caption（.. list-table:: / .. table:: 的参数），不能假设
        # children[0] 是 tgroup。
        tgroup = next((c for c in node.children if isinstance(c, nodes.tgroup)), None)
        if tgroup is None:
            return node.astext()
        caption = next((c for c in node.children if isinstance(c, nodes.title)), None)
        cap = ("*" + self._inline_str(caption) + "*\n\n") if caption is not None else ""
        header: list[list[str]] = []
        rows: list[list[str]] = []
        for child in tgroup.children:
            if isinstance(child, nodes.thead):
                header = [self._row_cells(r) for r in child.children if isinstance(r, nodes.row)]
            elif isinstance(child, nodes.tbody):
                rows = [self._row_cells(r) for r in child.children if isinstance(r, nodes.row)]
        if not rows and not header:
            return cap + node.astext()
        if not header:
            header, rows = (rows[:1] if rows else []), rows[1:]
        if not header:
            return cap + node.astext()
        ncols = max(len(header[0]), max((len(r) for r in rows), default=0))
        def padrow(r): return (r + [""] * ncols)[:ncols]
        lines = ["| " + " | ".join(padrow(header[0])) + " |"]
        lines.append("| " + " | ".join("---" for _ in range(ncols)) + " |")
        for r in rows:
            lines.append("| " + " | ".join(padrow(r)) + " |")
        return cap + "\n".join(lines)

    def _row_cells(self, row) -> list[str]:
        cells = []
        for entry in row.children:
            if not isinstance(entry, nodes.entry):
                continue
            text = self._render_blocks(list(entry.children), level=0)
            text = text.replace("\n", " ").replace("|", "\\|").strip()
            cells.append(text)
        return cells

    def _figure(self, node: nodes.figure) -> str:
        parts = []
        for child in node.children:
            if isinstance(child, nodes.image):
                parts.append(self._image(child))
            elif isinstance(child, nodes.caption):
                parts.append("*" + self._inline_str(child) + "*")
            elif isinstance(child, nodes.legend):
                parts.append(self._render_blocks(child.children, level=0))
        return "\n\n".join(p for p in parts if p)

    @staticmethod
    def _image(node) -> str:
        uri = node.get("uri", "")
        alt = node.get("alt", "")
        return f"![{alt}]({uri})"

    def _definition_list(self, node, level: int) -> str:
        parts = []
        for item in node.children:
            if not isinstance(item, nodes.definition_list_item):
                continue
            term = body = ""
            for c in item.children:
                if isinstance(c, nodes.term):
                    term = self._inline_str(c)
                elif isinstance(c, nodes.definition):
                    body = self._render_blocks(c.children, level)
            entry = f"**{term}**" if term else ""
            if body:
                entry += "\n: " + body.replace("\n", "\n  ")
            parts.append(entry)
        return "\n\n".join(parts)

    def _option_list(self, node) -> str:
        parts = []
        for item in node.children:
            if not isinstance(item, nodes.option_list_item):
                continue
            opt = desc = ""
            for c in item.children:
                if isinstance(c, nodes.option_group):
                    opt = " ".join(o.astext() for o in c.children)
                elif isinstance(c, nodes.description):
                    desc = self._inline_str(c)
            parts.append((f"`{opt}`" if opt else "") + ((" — " + desc) if desc else ""))
        return "\n\n".join(parts)

    def _field_list(self, node, level: int) -> str:
        parts = []
        for f in node.children:
            if not isinstance(f, nodes.field):
                continue
            name = body = ""
            for c in f.children:
                if isinstance(c, nodes.field_name):
                    name = c.astext()
                elif isinstance(c, nodes.field_body):
                    body = self._render_blocks(c.children, level)
            parts.append(f"**{name}**: {body.replace(chr(10), ' ')}".rstrip())
        return "\n\n".join(parts)

    # -- 链接解析 / 工具 --------------------------------------------------
    def _resolve_doc(self, docpath: str) -> str:
        cand = posixpath.normpath(posixpath.join(self.source_dir, docpath))
        if (cand + ".rst") in self.all_paths:
            return cand + ".md"
        return ""

    @staticmethod
    def _yaml_value(text: str) -> str:
        # 简单 YAML 标量转义：含特殊字符则加双引号
        if text and any(ch in text for ch in ":#{}[]&*!|>'\"%@`,"):
            return '"' + text.replace("\\", "\\\\").replace('"', '\\"') + '"'
        return text


# ----------------------------------------------------------------------------
# 解析与主流程
# ----------------------------------------------------------------------------

def parse_rst(text: str):
    warn = io.StringIO()
    return publish_doctree(
        text,
        settings_overrides={
            "report_level": 5,
            "halt_level": 5,
            "warning_stream": warn,
            "exit_status_level": 5,
            "file_insertion_enabled": False,
            "raw_enabled": True,
            "input_encoding": "utf-8-sig",
            "doctitle_xform": True,
            "sectsubtitle_xform": True,
        },
    )


def iter_rst_files(input_root: Path, dirs: list[str]):
    for d in dirs:
        base = input_root / d
        if not base.is_dir():
            continue
        for p in sorted(base.rglob("*.rst")):
            yield p


# ----------------------------------------------------------------------------
# 索引生成（输出根目录 index.md）
# ----------------------------------------------------------------------------

_DIR_DESC = {
    "about": "关于 Godot：项目介绍、FAQ、许可证、发布策略、系统要求等。",
    "getting_started": "新手入门（step by step）：从安装到第一个游戏的核心概念。",
    "tutorials": "按主题组织的教程：2D/3D、物理、着色器、动画、UI、网络、导出等。",
    "engine_details": "引擎内部细节：编译、文件格式、底层实现与 API 绑定。",
    "classes": "API 类参考：所有内置类的属性、方法、信号、枚举与常量。",
}


def _index_escape(text: str) -> str:
    """转义会破坏 Markdown 链接文本的字符。"""
    return (
        text.replace("\\", "")
        .replace("[", "\\[")
        .replace("]", "\\]")
        .replace("\n", " ")
        .strip()
    )


def _emit_tree(node: dict, out: list[str], depth: int) -> None:
    """递归输出嵌套 bullet：子目录为粗体 label，文件为链接。"""
    indent = "  " * depth
    for key in sorted(k for k in node if k != "__files__"):
        out.append(f"{indent}- **{key}/**")
        _emit_tree(node[key], out, depth + 1)
    for rel, title in sorted(node.get("__files__", [])):
        out.append(f"{indent}- [{_index_escape(title) or rel}]({rel})")


def _render_tree(files: list[tuple[str, str]], top: str) -> list[str]:
    """files: [(md_relpath, title)]，均以 ``top/`` 开头；返回嵌套 bullet 列表。"""
    root: dict = {}
    for rel, title in files:
        sub = rel[len(top) + 1 :]  # 去掉 "top/" 前缀
        parts = sub.split("/") if sub else []
        node = root
        for p in parts[:-1]:
            node = node.setdefault(p, {})
        node.setdefault("__files__", []).append((rel, title))
    out: list[str] = []
    _emit_tree(root, out, 0)
    return out


def build_index(entries: list[tuple[str, str]], output_root: Path) -> None:
    """在 output_root 写出 index.md，按顶级目录分组索引全部文档。"""
    by_top: dict[str, list[tuple[str, str]]] = {}
    for rel, title in entries:
        top = rel.split("/", 1)[0]
        by_top.setdefault(top, []).append((rel, title))

    order = ["about", "getting_started", "tutorials", "engine_details", "classes"]
    order += [t for t in by_top if t not in order]

    lines = [
        "# Godot 文档索引",
        "",
        f"> 由 `rst_to_md.py` 自动生成，共 **{len(entries)}** 篇文档。"
        "链接相对本文件（`index.md`）。",
        "",
        "## 目录",
        "",
    ]
    for top in order:
        if top in by_top:
            lines.append(f"- [{top}](#{top}) — {len(by_top[top])} 篇")
    lines.append("")

    for top in order:
        files = sorted(by_top.get(top, []), key=lambda x: x[0])
        if not files:
            continue
        lines += [f"## {top}", "", f"共 **{len(files)}** 篇。"]
        desc = _DIR_DESC.get(top)
        if desc:
            lines += ["", desc]
        lines.append("")
        tree = _render_tree(files, top)
        lines += tree if tree else ["（无）"]
        lines.append("")

    (output_root / "index.md").write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"索引: {output_root / 'index.md'}（{len(entries)} 篇）")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Convert Godot RST docs to AI-friendly Markdown.")
    ap.add_argument("--input", default=r"D:\VSCodeProjects\godot-docs",help="godot-docs 根目录（含 conf.py）")
    ap.add_argument("--output", default=r"D:\VSCodeProjects\godot-skills\godot-docs-search\references\godot-docs", help="输出根目录")
    ap.add_argument(
        "--dirs",
        default="about,classes,engine_details,getting_started,tutorials",
        help="逗号分隔的文档目录名",
    )
    ap.add_argument("--limit", type=int, default=0, help="仅转换前 N 个（调试用，0=全部）")
    args = ap.parse_args(argv)

    # 避免 Windows 控制台代码页导致中文输出乱码
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8")
        except Exception:
            pass

    here = Path(__file__).resolve().parent
    if args.input:
        input_root = Path(args.input).resolve()
    else:
        candidates = [here, here.parent, Path.cwd()]
        input_root = next((c for c in candidates if (c / "conf.py").exists()), here.parent)
    if not (input_root / "conf.py").exists():
        sys.stderr.write(f"未在 {input_root} 找到 conf.py，请用 --input 指定 godot-docs 根目录。\n")
        return 2

    output_root = Path(args.output).resolve()
    dirs = [d.strip() for d in args.dirs.split(",") if d.strip()]

    register_roles()
    register_directives()

    # 预扫描所有 rst 相对路径（posix），用于 :doc: 链接解析
    all_paths: set[str] = set()
    rst_files: list[Path] = []
    for p in iter_rst_files(input_root, dirs):
        rel = p.relative_to(input_root).as_posix()
        all_paths.add(rel)
        rst_files.append((p, rel))
    rst_files.sort(key=lambda x: x[1])

    if args.limit:
        rst_files = rst_files[: args.limit]

    total = len(rst_files)
    print(f"输入: {input_root}")
    print(f"输出: {output_root}")
    print(f"目录: {', '.join(dirs)}")
    print(f"待转换: {total} 个 RST 文件\n")

    ok = 0
    errors: list[tuple[str, str]] = []
    entries: list[tuple[str, str]] = []  # (md_relpath_posix, title) 供索引使用
    for i, (rst_path, rel) in enumerate(rst_files, 1):
        try:
            text = rst_path.read_text(encoding="utf-8-sig")
            doctree = parse_rst(text)
            writer = MarkdownWriter(rel, all_paths)
            md = writer.convert(doctree)
            out_path = output_root / Path(*Path(rel).parts)  # mirror 相对路径
            out_path = out_path.with_suffix(".md")
            out_path.parent.mkdir(parents=True, exist_ok=True)
            out_path.write_text(md, encoding="utf-8")
            md_rel = Path(rel).with_suffix(".md").as_posix()
            entries.append((md_rel, writer.title))
            ok += 1
        except Exception as e:  # noqa: BLE001
            errors.append((rel, f"{type(e).__name__}: {e}"))
        if i % 100 == 0:
            print(f"  … {i}/{total}", flush=True)

    if entries:
        build_index(entries, output_root)

    print(f"\n完成: {ok}/{total} 成功，{len(errors)} 失败")
    if errors:
        print("\n失败列表（前 30）:")
        for rel, msg in errors[:30]:
            print(f"  - {rel}: {msg}")
    return 0 if not errors else 1


if __name__ == "__main__":
    raise SystemExit(main())
