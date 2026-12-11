"""Catch missing HTML elements referenced by the browser code before Chromium runs."""
import re
import unittest
from collections import Counter
from pathlib import Path
from html.parser import HTMLParser

class IDs(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=[]
    def handle_starttag(self,tag,attrs):
        self.ids.extend(v for k,v in attrs if k=="id")

class WebContractTests(unittest.TestCase):
    def test_dom_contract(self):
        root=Path(__file__).resolve().parents[1]/"cf_agent"/"web"
        parser=IDs()
        parser.feed((root/"index.html").read_text(encoding="utf-8"))
        duplicates=[k for k,v in Counter(parser.ids).items() if v>1]
        self.assertEqual(duplicates,[])
        js=(root/"app.js").read_text(encoding="utf-8")
        refs=set(re.findall(r'\$\("([^"]+)"\)',js))|set(re.findall(r'\btext\("([^"]+)"',js))
        self.assertIn("saveDraft",refs)
        self.assertEqual(refs-set(parser.ids),set())
