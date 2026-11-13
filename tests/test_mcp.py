import importlib.util
import unittest
from pathlib import Path


CALCULATOR = Path(__file__).resolve().parent.parent / 'mcp-server' / 'app' / 'calculator.py'
SPEC = importlib.util.spec_from_file_location('harness_mcp_calculator', CALCULATOR)
MODULE = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(MODULE)


class CalculatorTest(unittest.TestCase):
    def test_approved_arithmetic_and_functions(self):
        self.assertEqual(MODULE.calculate_expression('2 + sqrt(16) * 3'), 14)

    def test_python_object_traversal_is_rejected(self):
        expression = "[x for x in ().__class__.__base__.__subclasses__() if x.__name__ == 'Popen']"
        with self.assertRaises(ValueError):
            MODULE.calculate_expression(expression)


if __name__ == '__main__':
    unittest.main()
