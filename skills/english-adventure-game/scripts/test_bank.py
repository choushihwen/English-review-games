import json
from pathlib import Path
import unittest
from check_bank import review

class BankTest(unittest.TestCase):
    def setUp(self):
        assets = Path(__file__).resolve().parents[1] / 'assets'
        self.lesson, self.bank = [json.loads((assets/k).read_text(encoding='utf8'))
                                  for k in ['lesson.sample.json','sample.json']]
        self.q = self.bank['questions'][0]

    def run_check(self):
        return review(self.lesson, self.bank)

    def test_valid(self):
        self.assertEqual(self.run_check(), [])

    def test_hint(self):
        self.q['hint'] = '答案ＧＥＴ  UP！'
        self.assertIn('提示', self.run_check()[0])

    def test_word_boundary(self):
        self.q['prompt'] = 'Forget up above.'
        self.assertEqual(self.run_check(), [])

    def test_prompt(self):
        self.q['prompt'] = 'I get up.'
        self.assertIn('題幹', self.run_check()[0])

    def test_count(self):
        self.lesson['question_count'] = 5
        self.assertRaises(ValueError, self.run_check)

    def test_grade(self):
        self.lesson['grade'] = 5
        self.assertRaises(ValueError, self.run_check)

    def test_similar(self):
        self.q['options'].append('Get up!')
        self.assertIn('標點', self.run_check()[0])

    def test_missing(self):
        self.lesson['vocabulary'].append('go home')
        self.assertIn('go home', self.run_check()[0])

    def test_wrong_key(self):
        self.q['answer'] = 'fly'
        self.assertRaises(ValueError, self.run_check)

    def test_duplicate(self):
        self.q['options'].append('GET UP')
        self.assertRaises(ValueError, self.run_check)

if __name__ == '__main__':
    unittest.main()
