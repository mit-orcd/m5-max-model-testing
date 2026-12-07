import html
from html.parser import HTMLParser
from pathlib import Path
import sys
import tempfile
import unittest
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'scripts'))
import make_prompt_catalogue as cat
from operations_core import load_suite,build_prompt

class Page(HTMLParser):
    def __init__(self):
        super().__init__();self.ids=[];self.pre=False;self.prompts=[];self.links=[]
    def handle_starttag(self,tag,attrs):
        attrs=dict(attrs)
        if 'id' in attrs:self.ids.append(attrs['id'])
        if tag=='pre':self.pre=True;self.prompts.append('')
        if tag=='a':self.links.append(attrs.get('href',''))
    def handle_endtag(self,tag):
        if tag=='pre':self.pre=False
    def handle_data(self,data):
        if self.pre:self.prompts[-1]+=data

class PromptCatalogueTests(unittest.TestCase):
    def test_all_operations_include_exact_evidence_without_answer_keys(self):
        entries={e['id']:e for e in cat.catalogue()}
        cases,vocab,_=load_suite()
        self.assertEqual(sum(k.startswith('operations-') for k in entries),len(cases))
        for case in cases:
            self.assertEqual(entries['operations-'+case['id']]['prompt'],build_prompt(case,vocab))
        self.assertEqual(entries['speed-prefill']['prompt'].count(cat.bench.PREFILL_UNIT),670)

    def test_downloads_and_html_preserve_every_full_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            entries=cat.write_catalogue(tmp);root=Path(tmp)
            page=Page();page.feed((root/'prompt-catalogue.html').read_text())
            self.assertEqual(page.prompts,[e['prompt'] for e in entries])
            self.assertEqual(len(page.ids),len(set(page.ids)))
            for suffix in ['txt','md']:
                text=(root/f'prompt-catalogue.{suffix}').read_text()
                for e in entries:self.assertIn(e['prompt'],text)
            self.assertIn('prompt-catalogue.md',page.links)
            self.assertIn('prompt-catalogue.txt',page.links)
            self.assertEqual(len([e for e in entries if e['kind']=='Dynamic template']),3)

    def test_markup_and_trailing_spaces_survive_safely(self):
        text='</pre><script>alert(1)</script>  \n\t'
        rendered=cat.escape_prompt(text)
        self.assertNotIn('<script>',rendered)
        self.assertEqual(html.unescape(rendered),text)
        self.assertNotIn('  \n',rendered)
        self.assertGreater(len(cat.fence('```code```')),3)
