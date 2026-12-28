"""Regression tests for the owned public repository overview."""
from importlib.util import module_from_spec, spec_from_file_location
from pathlib import Path
import sys
import tempfile
import unittest

spec = spec_from_file_location('refresh_stats', Path(__file__).with_name('refresh-stats.py'))
module = module_from_spec(spec)
sys.modules[spec.name] = module
spec.loader.exec_module(module)


def repo(identifier, stars=0, forks=0, **extra):
    return dict(id=identifier, owner={'login': 'xie480'}, private=False,
                stargazers_count=stars, forks_count=forks, fork=False) | extra


class RepositoryOverviewTests(unittest.TestCase):
    def test_multiple_pages_include_public_forks(self):
        pages = {1: ([repo(1, 3, 1), repo(2, 7, 2, fork=True)], True),
                 2: ([repo(3, 5, 4)], False)}
        self.assertEqual(module.repository_totals(pages.__getitem__), (3, 15, 7))

    def test_empty_page(self):
        self.assertEqual(module.repository_totals(lambda _: ([], False)), (0, 0, 0))

    def test_reject_duplicate_private_other_owner_and_bad_counts(self):
        invalid = [
            [repo(1), repo(1)], [repo(1, private=True)],
            [repo(2, owner={'login': 'different'})], [repo(3, -1)],
            [repo(4, forks=True)],
        ]
        for records in invalid:
            with self.subTest(records=records), self.assertRaises(ValueError):
                module.repository_totals(lambda _: (records, False))

    def test_reject_incomplete_pagination(self):
        with self.assertRaises(ValueError):
            module.repository_totals(lambda _: ([], True))

    def test_svg_preserves_layout_and_updates_values(self):
        result = module.render_repository_overview((37, 66, 6))
        template = Path(module.REPOSITORY_OVERVIEW_TEMPLATE).read_text()
        self.assertEqual(result.decode(), template.replace('{repositories}', '37')
                         .replace('{stars}', '66').replace('{forks}', '6'))
        self.assertIn(b'37 public repositories, 66 total stars, 6 total forks', result)

    def test_preserve_on_failure_and_skip_if_unchanged(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            data = lambda _: ([repo(1, 3, 2)], False)
            target = output / 'repository-overview.svg'
            self.assertEqual(module.refresh_repository_overview(output, data)['status'], 'updated')
            initial = target.read_bytes()
            initial_mtime = target.stat().st_mtime_ns
            self.assertEqual(module.refresh_repository_overview(output, data)['status'], 'unchanged')
            self.assertEqual(target.stat().st_mtime_ns, initial_mtime)

            def failure(_):
                raise OSError('Network unavailable')
            self.assertEqual(module.refresh_repository_overview(output, failure)['status'], 'retained')
            self.assertEqual(target.read_bytes(), initial)
            self.assertEqual(module.refresh_repository_overview(output, lambda _: ([repo(1, 9, 2)], False))['status'], 'updated')
            self.assertNotEqual(target.read_bytes(), initial)

    def test_target_symlink_is_not_written(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)
            sentinel = output / 'sentinel'
            sentinel.write_bytes(b'keep')
            (output / 'repository-overview.svg').symlink_to(sentinel)
            self.assertEqual(module.refresh_repository_overview(output, lambda _: ([repo(1)], False))['status'], 'retained')
            self.assertEqual(sentinel.read_bytes(), b'keep')


if __name__ == '__main__':
    unittest.main()
