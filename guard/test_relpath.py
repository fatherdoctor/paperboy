"""Exercise Windows path handling on any host without running the push guard."""

import ntpath
import unittest
from unittest.mock import patch

if __package__:
    from . import push_guard
else:
    import push_guard


class NamesPathTests(unittest.TestCase):
    def windows_path(self, names):
        with patch.object(push_guard, "os", path=ntpath, sep=ntpath.sep):
            return push_guard._names_path(names, r"C:\repo")

    def test_same_drive(self):
        self.assertEqual(self.windows_path(r"C:\repo\guard\names.txt"), "guard/names.txt")

    def test_cross_drive(self):
        self.assertEqual(self.windows_path(r"D:\guard\names.txt"), "D:/guard/names.txt")


if __name__ == "__main__":
    unittest.main()
