import unittest
from playlist_generator.utils.camelot_utils import key_to_camelot, camelot_to_coords

class TestCamelotUtils(unittest.TestCase):
    def test_key_to_camelot(self):
        self.assertEqual(key_to_camelot('C'), '8B')
        self.assertEqual(key_to_camelot('Am'), '8A')

    def test_camelot_to_coords(self):
        self.assertEqual(camelot_to_coords('8B'), (8, 'B'))
        self.assertEqual(camelot_to_coords('8A'), (8, 'A'))

if __name__ == '__main__':
    unittest.main()
