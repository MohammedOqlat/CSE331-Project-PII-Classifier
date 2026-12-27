import unittest
from evaluate import precision_recall


class TestTool(unittest.TestCase):
    def test_national_id(self):
        from classifier import load_rules, classify
        rules = load_rules('data/rules.csv')
        result = classify('national_id', 'university', rules)
        self.assertEqual(result['role'], 'direct')

    def test_unknown_field(self):
        from classifier import load_rules, classify
        rules = load_rules('data/rules.csv')
        result = classify('xyz', 'shopping', rules)
        self.assertEqual(result['role'], 'review')

    def test_department(self):
        from classifier import load_rules, classify
        rules = load_rules('data/rules.csv')
        result = classify('department', 'university', rules)
        self.assertEqual(result['sensitive'], 'no')
        result = classify('department', 'healthcare', rules)
        self.assertEqual(result['sensitive'], 'yes')

    def test_notes(self):
        from classifier import load_rules, classify
        rules = load_rules('data/rules.csv')
        result = classify('notes', 'university', rules)
        self.assertEqual(result['role'], 'review')

    def test_email_input(self):
        from checks import check_input
        self.assertNotEqual(check_input('ali@mail.com', 'university'), '')

    def test_invalid_scenario(self):
        from checks import check_input
        self.assertNotEqual(check_input('city', 'bank'), '')

    def test_check_synthetic(self):
        from checks import check_synthetic
        records = [{'record_id': '123'}]
        self.assertFalse(check_synthetic(records))

    def test_k_value(self):
        from kanonymity import k_value
        groups = {('a',): 3, ('b',): 1}
        self.assertEqual(k_value(groups), 1)

    def test_precision_recall(self):
        expected = ['direct', 'quasi', 'quasi']
        predicted = ['direct', 'direct', 'quasi']
        result = precision_recall(expected, predicted, 'direct')
        self.assertEqual(result, (0.5, 1.0))
