"""Generate management pages for both release profiles."""
from pathlib import Path
import manage_resources, manage_planets, manage_automation, manage_leaders, manage_diplomacy
from management_ui import Book, ROOT


def generate():
    book = Book()
    for module in (manage_resources, manage_planets, manage_automation, manage_leaders, manage_diplomacy):
        module.build(book)
    decisions = manage_planets.exclusions(book)
    diplomacy = manage_diplomacy.opinion_files(book)
    return {**book.files(), **diplomacy, "common/decisions/auto_qol_manage_exclusion.txt": decisions}


def build(root=ROOT):
    for name, data in generate().items():
        path = Path(root) / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(data, encoding="utf-8-sig" if path.suffix == ".yml" else "utf-8")


if __name__ == "__main__":
    build()

