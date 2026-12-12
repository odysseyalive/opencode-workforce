import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))

from greeter import greet  # noqa: E402


class Greet(unittest.TestCase):
    def test_greet(self):
        self.assertEqual("hello, ada", greet("ada"))


if __name__ == "__main__":
    unittest.main()
