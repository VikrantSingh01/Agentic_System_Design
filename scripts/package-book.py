"""Package the PDF and its relative resource targets without machine-local paths."""

from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile


def package_book(root: Path) -> Path:
    pdf = root / "book" / "building-agentic-systems.pdf"
    docs = root / "docs"
    required = [
        pdf, docs / "index.html",
        docs / "companion" / "northstar" / "index.html",
        docs / "companion" / "northstar" / "reference.py",
    ]
    for file in required:
        if not file.is_file():
            raise FileNotFoundError(f"Missing offline publication file: {file}")
    output = root / "book" / "building-agentic-systems-offline.zip"
    files = [pdf, *sorted(file for file in docs.rglob("*") if file.is_file())]
    with ZipFile(output, "w", compression=ZIP_DEFLATED) as archive:
        for file in files:
            archive.write(file, file.relative_to(root).as_posix())
    with ZipFile(output) as archive:
        invalid = archive.testzip()
        if invalid:
            raise ValueError(f"Corrupt offline publication entry: {invalid}")
    return output


if __name__ == "__main__":
    artifact = package_book(Path(__file__).resolve().parents[1])
    print(f"Built {artifact.name}: portable PDF, web reader, and offline resources.")
