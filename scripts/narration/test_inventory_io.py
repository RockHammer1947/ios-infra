"""Per-invocation IO reuse must not weaken byte or editorial validation."""
from collections import Counter
import copy
from contextlib import contextmanager
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import test_production_preflight as fixtures
import production_preflight as target
from production_preflight import inventory, pin
from validate_editorial_pilots import verify_pending_documents, verify_pending_pilot


class InventoryIOTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        fixtures.ProductionPreflightTests.setUpClass()
        cls.shared = fixtures.ProductionPreflightTests
        expected_root = os.environ.get('NARRATION_EXPECT_TMP_ROOT')
        if expected_root:
            assert cls.shared.root.resolve().is_relative_to(Path(expected_root).resolve())
            assert os.path.ismount('/Volumes/local')

    @classmethod
    def tearDownClass(cls):
        cls.shared.tearDownClass()

    def test_core_bytes_read_once_and_book_map_rehashed_at_completion(self):
        counts = Counter()
        original = Path.open
        def opened(path, mode='r', *args, **kwargs):
            if 'r' in mode:
                counts[str(path)] += 1
            return original(path, mode, *args, **kwargs)
        with patch.object(Path, 'open', opened):
            result = inventory(self.shared.book, self.shared.core, self.shared.root)
        self.assertEqual(result, self.shared.base)
        root = self.shared.root.resolve()
        core_paths = [path for path in counts if Path(path).is_relative_to(root / 'content')
                      or Path(path).is_relative_to(root / 'scripts')]
        self.assertEqual(len(core_paths), 1944)
        self.assertEqual(max(counts[path] for path in core_paths), 1)
        self.assertEqual(counts[str(self.shared.book.resolve())], 2)
        self.assertEqual(counts[str(self.shared.core.resolve())], 2)

    def folder(self):
        temporary = tempfile.TemporaryDirectory(dir=self.shared.root)
        self.addCleanup(temporary.cleanup)
        return Path(temporary.name)

    def test_reader_deduplicates_one_path_but_hashes_identical_distinct_files(self):
        root = self.folder()
        first, second = root / 'one.json', root / 'two.json'
        fixtures.save(first, {'x': 1})
        second.write_bytes(first.read_bytes())
        expected = pin(first, root)
        counts = Counter()
        original = Path.open
        def opened(path, mode='r', *args, **kwargs):
            if 'r' in mode:
                counts[str(path)] += 1
            return original(path, mode, *args, **kwargs)
        reader = target.PinnedJSONReader()
        with patch.object(Path, 'open', opened):
            self.assertEqual(reader.read(first, [root], expected)[1], {'x': 1})
            self.assertEqual(reader.read(first, [root], expected)[1], {'x': 1})
            self.assertEqual(reader.read(second, [root])[1], {'x': 1})
        self.assertEqual(sum(counts.values()), 2)
        with self.assertRaises(ValueError):
            reader.read(first, [root], {**expected, 'sha256': '0' * 64})
        reader.verify_unchanged()

    def test_new_reader_rehashes_same_size_changed_bytes(self):
        root = self.folder()
        path = root / 'source.json'
        fixtures.save(path, {'x': 1})
        expected = pin(path, root)
        reader = target.PinnedJSONReader()
        reader.read(path, [root], expected)
        fixtures.save(path, {'x': 2})
        self.assertEqual(path.stat().st_size, expected['bytes'])
        with self.assertRaises(ValueError):
            reader.verify_unchanged()
        with self.assertRaises(ValueError):
            target.PinnedJSONReader().read(path, [root], expected)
        self.assertEqual(target.PinnedJSONReader().read(path, [root])[1], {'x': 2})

    def test_reader_rejects_ambiguous_json_bool_size_and_escape(self):
        root = self.folder()
        path = root / 'source.json'
        for text in ('{"x":1,"x":2}', '{"x":NaN}', '{"x":1e999}'):
            path.write_text(text)
            with self.assertRaises(ValueError):
                target.PinnedJSONReader().read(path, [root])
        fixtures.save(path, {'x': 1})
        with self.assertRaises(ValueError):
            target.PinnedJSONReader().read(path, [root], {**pin(path, root), 'bytes': True})
        with tempfile.TemporaryDirectory() as outside:
            external = Path(outside) / 'external.json'
            fixtures.save(external, {'x': 1})
            link = root / 'escape.json'
            link.symlink_to(external)
            with self.assertRaises(ValueError):
                target.PinnedJSONReader().read(link, [root])

    def test_reader_detects_identical_byte_symlink_retargeting(self):
        root = self.folder()
        first, second, link = (root / name for name in ('first.json', 'second.json', 'link.json'))
        fixtures.save(first, {'x': 1})
        second.write_bytes(first.read_bytes())
        link.symlink_to(first)
        reader = target.PinnedJSONReader()
        reader.read(link, [root])
        link.unlink()
        link.symlink_to(second)
        with self.assertRaises(ValueError):
            reader.verify_unchanged()

    def test_reader_detects_file_change_during_read(self):
        root = self.folder()
        path = root / 'source.json'
        fixtures.save(path, {'x': 1})
        original = Path.open
        class Interrupted:
            def __init__(self, stream):
                self.stream = stream
            def read(self, length):
                data = self.stream.read(length)
                with original(path, 'wb') as changed:
                    changed.write(data.replace(b'1', b'2'))
                return data
        @contextmanager
        def opened(source, mode='r', *args, **kwargs):
            with original(source, mode, *args, **kwargs) as stream:
                yield Interrupted(stream) if 'r' in mode else stream
        with patch.object(Path, 'open', opened), self.assertRaises(ValueError):
            target.PinnedJSONReader().read(path, [root])

    def test_document_checks_match_path_entry_and_reject_partial_or_stale_data(self):
        root = self.shared.root.resolve()
        manuscript = root / 'content/de-DE/chapter-01.json'
        review = manuscript.with_name('chapter-01.review.json')
        script_root = root / 'scripts'
        expected = verify_pending_pilot(self.shared.book, manuscript, review, script_root)
        reader = target.PinnedJSONReader()
        book_pin, book = reader.read(self.shared.book, [root])
        chapter_pin, chapter = reader.read(manuscript, [root])
        _, record = reader.read(review, [root])
        scripts = {}
        for mode in ('original', 'interpretation'):
            path = script_root / record['scriptsDirectory'] / f'chapter-01-{mode}.script.json'
            _, document = reader.read(path, [root])
            scripts[mode] = {'path': path, 'document': document}
        def check(chapter_hash=chapter_pin['sha256'], values=scripts):
            return verify_pending_documents(book, book_pin['sha256'], chapter, chapter_hash,
                                            record, values, manuscript, script_root)
        self.assertEqual(check(), expected)
        with self.assertRaises(ValueError):
            check(chapter_hash='0' * 64)
        with self.assertRaises(ValueError):
            check(values={'original': scripts['original']})
        wrong = copy.deepcopy(scripts)
        wrong['interpretation']['document']['lines'] = ['Missing reading']
        with self.assertRaises(ValueError):
            check(values=wrong)
        reader.verify_unchanged()


if __name__ == '__main__':
    unittest.main()
