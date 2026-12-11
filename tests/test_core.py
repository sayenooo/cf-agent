import unittest
from unittest.mock import patch
from cf_agent.core import parse_problem, require_practice, analytics

class Tests(unittest.TestCase):
    def test_urls(self):
        self.assertEqual(parse_problem('https://codeforces.com/problemset/problem/4/A'), (4, 'A'))
        self.assertEqual(parse_problem('https://codeforces.com/contest/123/problem/B2'), (123, 'B2'))
    def test_invalid_urls(self):
        for url in ['http://codeforces.com/contest/1/problem/A', 'https://evil.com/contest/1/problem/A', 'https://codeforces.com/gym/123/problem/A']:
            with self.assertRaises(ValueError): parse_problem(url)
    def test_confirmation(self):
        with self.assertRaises(ValueError): require_practice(1, False)
    @patch('cf_agent.core.api', return_value=[{'id':1,'phase':'CODING'}])
    def test_live(self, mock):
        with self.assertRaises(ValueError): require_practice(1, True)
    @patch('cf_agent.core.api', return_value=[{'id':1,'phase':'FINISHED'}])
    def test_finished(self, mock):
        require_practice(1, True)
        with self.assertRaises(ValueError): require_practice(2, True)
    @patch('cf_agent.core.api', side_effect=RuntimeError('offline'))
    def test_offline(self, mock):
        with self.assertRaises(RuntimeError): require_practice(1, True)
    @patch('time.sleep')
    @patch('cf_agent.core.api', side_effect=[[{'handle':'dearsaya'}], [{'verdict':'OK','problem':{'contestId':4,'index':'A','tags':['math']}}, {'verdict':'OK','problem':{'contestId':4,'index':'A','tags':['math']}}]])
    def test_analytics(self, api, sleep):
        self.assertEqual(analytics('dearsaya')['distinct_solved_in_sample'], 1)

if __name__ == '__main__': unittest.main()
