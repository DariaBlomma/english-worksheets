#!/usr/bin/env python3
"""Генератор индексных страниц (barrel imports) для GitHub Pages.

Каждая папка получает свой index.html со ссылками на все worksheet-файлы
и вложенные подпапки. Корневой index.html собирает всё вместе: секции по
папкам верхнего уровня, внутри — полное содержимое подпапок и файлов.

Запуск:  python3 generate_indexes.py
Названия ссылок берутся из <title> каждого html-файла (если тега нет —
используется имя файла).
"""

import html
import re
import urllib.parse
from pathlib import Path
from collections import Counter

ROOT = Path(__file__).resolve().parent

# Папки и служебные файлы, которые не попадают в индексы
SKIP_DIRS = {".git", ".idea", "node_modules", "__pycache__", "shared"}
SKIP_FILES = {"index.html", "generate_indexes.py", ".gitignore", ".gitattributes", "README.md"}

# Красивые названия для папок (если папки нет в словаре — имя приводится автоматически)
FOLDER_NAMES = {
    "ege": "ЕГЭ",
    "oge": "ОГЭ",
    "math": "Математика",
    "song_lyrics": "Song Lyrics",
    "speakout-a2": "Speakout A2",
    "criteria": "Criteria (критерии)",
    "grammar_topics": "Grammar Topics",
    "topic_examples": "Topic Examples",
    "exercises": "Exercises",
    "lexical topics": "Lexical Topics",
    "5th grade": "5th Grade",
}


def prettify_folder(name: str) -> str:
    """Spotlight6 -> Spotlight 6; unknown_folder -> Unknown Folder."""
    if name in FOLDER_NAMES:
        return FOLDER_NAMES[name]
    pretty = name.replace("_", " ")
    pretty = re.sub(r"(?<=\w)(?=[A-Z])", " ", pretty)  # вставить пробел перед заглавными
    return pretty.strip().title()


def natural_key(name: str):
    """Сортировка 01, 02, ..., 10 в естественном порядке."""
    return [int(part) if part.isdigit() else part.lower()
            for part in re.split(r"(\d+)", name)]


def extract_title(path: Path) -> str:
    try:
        text = path.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return path.stem
    match = re.search(r"<title[^>]*>(.*?)</title>", text, re.IGNORECASE | re.DOTALL)
    if match:
        title = html.unescape(re.sub(r"\s+", " ", match.group(1))).strip()
        if title:
            return title
    return path.stem


# Модуль (юнит учебника) в имени файла: Unit4a_..., Unit4a. ..., Unit4_...
UNIT_RE = re.compile(r"Unit\s*(\d+[a-zA-Z]?)(?![A-Za-z])")


def extract_module(filename: str) -> str | None:
    """'Unit4a. PresentSimple_Questions.html' -> 'Unit 4a'; без модуля — None."""
    match = UNIT_RE.search(filename)
    if not match:
        return None
    digits = re.match(r"\d+", match.group(1)).group()
    letter = match.group(1)[len(digits):].lower()
    return f"Unit {digits}{letter}"


def module_sort_key(path: Path):
    """Ключ сортировки файлов: по модулю, файлы без модуля — в конец списка."""
    match = UNIT_RE.search(path.name)
    if not match:
        return (1, 0, "", natural_key(path.name))
    token = match.group(1)
    digits = re.match(r"\d+", token).group()
    letter = token[len(digits):].lower()
    return (0, int(digits), letter, natural_key(path.name))


def file_label(path: Path) -> str:
    """Текст ссылки: 'Unit 4a — Заголовок страницы' (или просто заголовок)."""
    title = extract_title(path)
    module = extract_module(path.name)
    return f"{module} — {title}" if module else title


def url_path(rel_path: Path) -> str:
    """Относительный URL с правильным экранированием пробелов и спецсимволов."""
    return "/".join(urllib.parse.quote(part) for part in rel_path.parts)


def has_any_html(folder: Path) -> bool:
    """Есть ли в папке (включая подпапки) хоть один html-файл кроме index.html."""
    for entry in folder.rglob("*"):
        if entry.is_file() and entry.suffix.lower() == ".html" \
                and entry.name != "index.html":
            return True
    return False


def collect(folder: Path):
    """Возвращает (html-файлы, подпапки) папки, отсортированные естественно."""
    files, subdirs = [], []
    for entry in sorted(folder.iterdir(), key=lambda p: natural_key(p.name)):
        if entry.name.startswith(".") or entry.name in SKIP_FILES:
            continue
        if entry.is_dir():
            if entry.name not in SKIP_DIRS and has_any_html(entry):
                subdirs.append(entry)
        elif entry.suffix.lower() == ".html":
            files.append(entry)
    return files, subdirs


def file_list_html(folder: Path, base: Path = None, indent: str = "    ") -> str:
    """<ul> со ссылками на html-файлы папки.

    base — папка страницы, относительно которой строятся ссылки
    (None — ссылки внутри самой folder, для её index.html).
    """
    files, _ = collect(folder)
    if not files:
        return ""
    rel_folder = folder.relative_to(ROOT)
    rel_base = base if base is not None else rel_folder
    items = []
    for f in sorted(files, key=module_sort_key):
        href = url_path(rel_folder.relative_to(rel_base) / f.name)
        items.append(f'{indent}<li><a href="{href}">{html.escape(file_label(f))}</a></li>')
    return f"{indent}<ul>\n" + "\n".join(items) + f"\n{indent}</ul>\n"


def subdir_list_html(folder: Path, indent: str = "    ") -> str:
    """<ul> со ссылками на index.html подпапок (пути относительные)."""
    _, subdirs = collect(folder)
    if not subdirs:
        return ""
    items = [f'{indent}<li><a href="{url_path(Path(d.name) / "index.html")}">'
             f'{html.escape(prettify_folder(d.name))}</a> '
             f'<span class="folder-note">→ раздел</span></li>'
             for d in subdirs]
    return f"{indent}<ul>\n" + "\n".join(items) + f"\n{indent}</ul>\n"


STYLE = """
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            line-height: 1.6;
            color: #2c2c2c;
            max-width: 850px;
            margin: 0 auto;
            padding: 40px 20px;
            background-color: #f4f6fa;
        }
        h1 {
            font-family: Georgia, 'Times New Roman', serif;
            color: #003366;
            background-color: #ffffff;
            border-radius: 4px;
            border-bottom: 3px solid #003366;
            padding: 15px 20px;
            font-size: 28px;
            font-weight: normal;
        }
        h2 {
            font-family: Georgia, 'Times New Roman', serif;
            color: #003366;
            font-size: 22px;
            font-weight: normal;
            border-left: 4px solid #003366;
            padding: 8px 15px;
            margin-top: 35px;
            background-color: #e8edf5;
            border-radius: 0 4px 4px 0;
        }
        h2 a { color: #003366; text-decoration: none; }
        h2 a:hover { text-decoration: underline; }
        h3 {
            font-family: 'Segoe UI', sans-serif;
            color: #003366;
            text-transform: uppercase;
            letter-spacing: 1px;
            font-size: 14px;
            font-weight: 600;
            margin-top: 25px;
            margin-bottom: 10px;
            padding-bottom: 6px;
            border-bottom: 1px solid #c8d1e0;
        }
        h3 a { color: #003366; text-decoration: none; }
        h3 a:hover { text-decoration: underline; }
        ul { list-style: none; padding-left: 5px; }
        li { margin: 6px 0; padding-left: 24px; position: relative; }
        li::before {
            content: '▸';
            position: absolute;
            left: 5px;
            color: #003366;
        }
        a { color: #1a4d8f; text-decoration: none; }
        a:hover { text-decoration: underline; }
        .crumbs {
            color: #667;
            font-size: 14px;
            margin-bottom: 25px;
        }
        .crumbs a { color: #667; }
        .folder-note { color: #889; font-size: 13px; font-style: italic; }
    </style>
"""


def crumbs_html(rel: Path) -> str:
    """Навигационная цепочка «Главная / ЕГЭ / Grammar Topics».

    rel — путь папки относительно ROOT (Path('.') для корня).
    Текущая папка в цепочке — не ссылка.
    """
    if rel == Path("."):
        return '<a href="index.html">Главная</a>'
    home = "../" * len(rel.parts)
    parts = [f'<a href="{home}index.html">Главная</a>']
    parent_parts = rel.parts[:-1]
    for i, part in enumerate(parent_parts):
        href = "../" * (len(rel.parts) - i - 1) + "index.html"
        parts.append(f'<a href="{href}">{html.escape(prettify_folder(part))}</a>')
    parts.append(html.escape(prettify_folder(rel.parts[-1])))
    return " / ".join(parts)


def build_page(rel: Path, title: str, sections_html: str) -> str:
    """Собирает полный html индексной страницы папки rel."""
    return f"""<!DOCTYPE html>
<html lang="ru">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>{html.escape(title)}</title>
{STYLE}</head>
<body>
    <p class="crumbs">{crumbs_html(rel)}</p>
    <h1>{html.escape(title)}</h1>
{sections_html}</body>
</html>
"""


def generate_folder_index(folder: Path) -> Counter:
    """Генерирует index.html для папки и рекурсивно для подпапок."""
    stats = Counter()
    files, subdirs = collect(folder)
    rel = folder.relative_to(ROOT)

    sections = []
    if subdirs:
        sections.append("    <h2>Разделы</h2>\n")
        sections.append(subdir_list_html(folder))
    if files:
        sections.append("    <h2>Материалы</h2>\n")
        sections.append(file_list_html(folder))

    (folder / "index.html").write_text(
        build_page(rel, prettify_folder(folder.name), "".join(sections)),
        encoding="utf-8")
    stats["pages"] = 1
    stats["files"] = len(files)
    for sub in subdirs:
        sub_stats = generate_folder_index(sub)
        stats["pages"] += sub_stats["pages"]
        stats["files"] += sub_stats["files"]
    return stats


def recursive_listing(folder: Path, stats: Counter) -> str:
    """Полное рекурсивное содержимое папки для главной страницы:
    сначала файлы самой папки, затем подпапки как h3-секции
    (файлы идут первыми, чтобы не приклеиваться к списку последней подпапки)."""
    files, subdirs = collect(folder)
    out = []
    if files:
        out.append(file_list_html(folder, base=Path(".")))
        stats["files"] += len(files)
    for d in subdirs:
        out.append(f'    <h3><a href="{url_path(d.relative_to(ROOT) / "index.html")}">'
                   f'{html.escape(prettify_folder(d.name))}</a></h3>\n')
        inner = recursive_listing(d, stats)
        if inner:
            out.append(inner)
    return "".join(out)


def generate_root_index() -> Counter:
    """Корневой index.html: секции по папкам верхнего уровня + файлы в корне."""
    stats = Counter(pages=1)
    sections = []

    sections.append(file_list_html(ROOT) if collect(ROOT)[0] else "")

    for d in collect(ROOT)[1]:
        sections.append(f'    <h2><a href="{url_path(d.relative_to(ROOT) / "index.html")}">'
                        f'{html.escape(prettify_folder(d.name))}</a></h2>\n')
        sections.append(recursive_listing(d, stats))
        sub_stats = generate_folder_index(d)
        stats["pages"] += sub_stats["pages"]

    (ROOT / "index.html").write_text(
        build_page(Path("."), "English Worksheets — все материалы",
                   "".join(sections)), encoding="utf-8")
    return stats


if __name__ == "__main__":
    total = generate_root_index()
    print(f"Готово: {total['pages']} индексных страниц, {total['files']} материалов.")
