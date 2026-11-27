import importlib.util
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from zipfile import ZipFile


SPEC = importlib.util.spec_from_file_location(
    "book_package", Path(__file__).resolve().parents[1] / "scripts" / "package-book.py")
package = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(package)


class BookPackageTests(unittest.TestCase):
    def test_bundle_preserves_pdf_relative_resource_layout(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            names = [
                "book/building-agentic-systems.pdf", "docs/index.html",
                "docs/companion/northstar/index.html",
                "docs/companion/northstar/reference.py",
                "docs/visuals/agent-system-journey/index.html",
            ]
            for name in names:
                file = root / name
                file.parent.mkdir(parents=True, exist_ok=True)
                file.write_bytes(name.encode())
            output = package.package_book(root)
            with ZipFile(output) as archive:
                self.assertEqual(set(archive.namelist()), set(names))
                for name in names:
                    self.assertEqual(archive.read(name), name.encode())

    def test_missing_companion_blocks_packaging(self):
        with TemporaryDirectory() as directory:
            with self.assertRaises(FileNotFoundError):
                package.package_book(Path(directory))
