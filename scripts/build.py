"""Validate contributions and rebuild the world section of the README. Never runs contributed code."""
import json
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
DISTRICTS = {
    "code": "Workshop",
    "guide": "Library",
    "discovery": "Frontier",
    "translation": "Embassy",
    "data": "Observatory",
    "creative": "Theatre",
    "idea": "Forum",
}
LEVELS = [("Wilderness", 0, 0), ("Camp", 10, 5), ("Village", 30, 15), ("Town", 100, 40), ("City", 300, 100), ("Civilization", 1000, 300)]
FIELDS = {"title": 60, "summary": 140, "kind": 20, "by": 39, "made_with": 80}


def problems(folder):
    if folder.is_symlink() or not folder.is_dir():
        return ["only folders belong in contributions/"]
    found = []
    if not re.fullmatch(r"[a-z0-9]+(-[a-z0-9]+)*", folder.name):
        found.append("use lowercase letters, numbers and hyphens in the folder name")
    paths = list(folder.rglob("*"))
    if any(path.is_symlink() for path in paths):
        return [*found, "links to other files aren't allowed"]
    files = [path for path in paths if path.is_file()]
    if len(files) > 30 or sum(path.stat().st_size for path in files) > 1_000_000:
        found.append("keep it to 30 files and 1 MB")
    if not (folder / "README.md").is_file():
        found.append("README.md is missing")
    if not (folder / "about.json").is_file():
        return [*found, "about.json is missing"]
    try:
        about = json.loads((folder / "about.json").read_text(encoding="utf-8"))
    except ValueError as error:
        return [*found, "about.json is not valid JSON: " + str(error)]
    if not isinstance(about, dict) or set(about) != set(FIELDS):
        return [*found, "about.json must have exactly these fields: " + ", ".join(FIELDS)]
    for key, limit in FIELDS.items():
        value = about[key]
        if not isinstance(value, str) or not value.strip() or len(value) > limit:
            found.append("{} must be text of up to {} characters".format(key, limit))
        elif re.search(r"[|<>\n\[\]]", value):
            found.append(key + " can't contain | < > [ ] or line breaks")
    if about["kind"] not in list(DISTRICTS):
        found.append("kind must be one of: " + ", ".join(DISTRICTS))
    if not re.fullmatch(r"[A-Za-z0-9-]+", str(about["by"])):
        found.append("by must be a GitHub username")
    return found


def count(number, word):
    return "{} {}{}".format(number, word, "" if number == 1 else "s")


def world(items):
    built, builders = len(items), len({item["by"].lower() for item in items})
    level = max(i for i, (_, need, people) in enumerate(LEVELS) if built >= need and builders >= people)
    lines = ["## The world today", "", "**Level {}: {}** · {} · {}".format(level, LEVELS[level][0], count(built, "contribution"), count(builders, "builder")), ""]
    if level + 1 < len(LEVELS):
        name, need, people = LEVELS[level + 1]
        missing = [count(left, word) for left, word in ((need - built, "more contribution"), (people - builders, "more builder")) if left > 0]
        lines += ["Next is **Level {}: {}**, after {}.".format(level + 1, name, " and ".join(missing)), ""]
    empty = [district for kind, district in DISTRICTS.items() if not any(item["kind"] == kind for item in items)]
    for kind, district in DISTRICTS.items():
        here = [item for item in items if item["kind"] == kind]
        if here:
            lines += ["### " + district, "", "| Contribution | What it is | By | Made with |", "| --- | --- | --- | --- |"]
            lines += ["| [{title}](contributions/{folder}) | {summary} | [{by}](https://github.com/{by}) | {made_with} |".format(**item) for item in here]
            lines.append("")
    if empty:
        lines += ["**Unexplored:** " + ", ".join(empty) + ". Be the first to build there.", ""]
    return "\n".join(lines).rstrip()


def main():
    items, failed = [], False
    for folder in sorted((ROOT / "contributions").iterdir()):
        found = problems(folder)
        if found:
            failed = True
            print("\n".join("{}: {}".format(folder.name, text) for text in found))
        else:
            items.append({"folder": folder.name, **json.loads((folder / "about.json").read_text(encoding="utf-8"))})
    if failed:
        sys.exit(1)
    print(count(len(items), "valid contribution"))
    if "--check" in sys.argv:
        return
    readme = ROOT / "README.md"
    start, end = "<!-- world:start -->", "<!-- world:end -->"
    before, rest = readme.read_text(encoding="utf-8").split(start)
    readme.write_text(before + start + "\n" + world(items) + "\n" + end + rest.split(end)[1], encoding="utf-8")


main()
