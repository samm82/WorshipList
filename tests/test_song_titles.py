import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
import Helpers  # noqa: E402


class SongTitles(unittest.TestCase):
    def test_filename_is_independent_of_title(self):
        self.assertEqual(Helpers.songFileStem('Example: Who/What?'), 'Example WhoWhat')
        self.assertEqual(Helpers.songFileStem('Normal Title'), 'Normal Title')
        self.assertEqual(Helpers.songFileStem('?:*<>'), '')
        self.assertNotEqual(Helpers.songFileStem('CON').upper(), 'CON')

    def test_catalog_uses_header_and_actual_path(self):
        with TemporaryDirectory() as temp, patch.object(Helpers, 'getSetting', return_value=temp):
            directory = Path(temp)
            different = directory / 'old-name.txt'
            different.write_text('A Different Title?\n')
            normal = directory / 'Normal Title.txt'
            normal.write_text('Normal Title\n')
            (directory / 'blank.txt').touch()
            (directory / 'other.json').write_text('{}')
            (directory / 'subdir.txt').mkdir()
            self.assertEqual(list(Helpers.getValidSongs().items()), [
                ('A Different Title?', different), ('Normal Title', normal)])

    def test_duplicate_headers_do_not_hide_files(self):
        with TemporaryDirectory() as temp, patch.object(Helpers, 'getSetting', return_value=temp):
            paths = [Path(temp) / name for name in ('alpha.txt', 'beta.txt', 'third.txt')]
            for p, title in zip(paths, ['Example?', 'Example?', 'Example? [beta.txt]']):
                p.write_text(title)
            songs = Helpers.getValidSongs()
            self.assertEqual(len(songs), 3)
            self.assertEqual(set(songs.values()), set(paths))
            self.assertEqual(songs['Example? [beta.txt]'], paths[2])
            self.assertTrue(all(label.startswith('Example?') for label in songs))


if __name__ == '__main__':
    unittest.main()
