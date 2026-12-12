import csv
import random
import runpy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent


class CollageTests(unittest.TestCase):
    def test_sources(self):
        themes = {line.split()[0] for line in (ROOT / 'themes').read_text().splitlines()}
        self.assertEqual(len(themes), 27)
        for manifest, count, url in [('sources.tsv', 50, 4), ('motion-sources.tsv', 15, 2)]:
            with (ROOT / manifest).open() as f:
                rows = list(csv.reader(f, delimiter='\t'))
            self.assertEqual(len(rows), len(themes) * count)
            self.assertEqual(len({r[url] for r in rows}), len(rows))
            for theme in themes:
                self.assertEqual(len({r[1] for r in rows if r[0] == theme}), count)

    def test_cycle_boundaries(self):
        with tempfile.TemporaryDirectory() as folder:
            script = Path(folder) / 'rotate'
            script.write_bytes((ROOT / 'rotate').read_bytes())
            (script.parent / 'crops.json').write_bytes((ROOT / 'crops.json').read_bytes())
            module = runpy.run_path(str(script))
            self.addCleanup(module['lock'].close)
            random.seed(7)
            for size, count in [(15, 2), (50, 8), (50, 10)]:
                names = list(range(size))
                previous, queue, seen = [], [], []
                for _ in range(100):
                    batch, queue = module['draw'](names, queue, previous, count)
                    self.assertFalse(set(previous) & set(batch))
                    seen.extend(batch)
                    previous = batch
                for offset in range(0, len(seen) - size + 1, size):
                    self.assertCountEqual(names, seen[offset:offset + size])

    def test_manual_wallpaper_is_preserved(self):
        import fallback
        with tempfile.TemporaryDirectory() as folder:
            d = Path(folder)
            video = d / 'test' / 'collage-0.mp4'
            video.parent.mkdir()
            video.touch()
            (d / 'theme').write_text('test')
            (d / 'marker').write_text(str(video))
            (d / 'link').symlink_to(d / 'manual.png')
            with patch.multiple(fallback, folders=d, theme_file=d / 'theme',
                                marker=d / 'marker', link=d / 'link'):
                self.assertIsNone(fallback.paused())
                self.assertFalse(fallback.marker.exists())


if __name__ == '__main__':
    unittest.main()
