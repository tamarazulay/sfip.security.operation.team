import unittest
from fibonacci.fibonacci import fibonacci

class TestFibonacci(unittest.TestCase):
    def test_fibonacci_positive(self):
        self.assertEqual(fibonacci(1), 1)
        self.assertEqual(fibonacci(2), 1)
        self.assertEqual(fibonacci(3), 2)
        self.assertEqual(fibonacci(10), 55)

    def test_fibonacci_zero(self):
        self.assertEqual(fibonacci(0), 0)

    def test_fibonacci_negative(self):
        with self.assertRaises(ValueError):
            fibonacci(-1)

    def test_fibonacci_invalid_type(self):
        with self.assertRaises(ValueError):
            fibonacci('one')
            fibonacci(1.5)

if __name__ == '__main__':
    unittest.main()