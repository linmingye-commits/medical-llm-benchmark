import json
from pathlib import Path
import tempfile
import unittest

from adapters.qwen_a2 import Answers
from evaluation.submission import evaluate


class TokenFixture:
    """Only the token sequences observed in archived Qwen A answers."""
    def encode(self, label, **kwargs):
        return [45425] if label == 'NONE' else [int(c)+15 for c in label]

    def decode(self, seq, **kwargs):
        return 'NONE' if seq==[45425] else ''.join(str(x-15) for x in seq)


class Tokens(list):
    def __getitem__(self, item):
        return Tokens(super().__getitem__(item))

    def tolist(self):
        return list(self)


class TestsA2(unittest.TestCase):
    def test_exhaustive(self):
        for n in range(1,21):
            g = Answers(TokenFixture(), list(range(n)), [151645,151643])
            allowed = g.callback(2)
            visited = []
            def walk(prefix):
                for token in allowed(0, Tokens([999,888]+prefix)):
                    new = prefix+[token]
                    if token in g.stops:
                        visited.append(g.answer(new))
                    else:
                        walk(new)
            walk([])
            self.assertCountEqual(visited, ['NONE', *map(str, range(n))]*2)

    def test_invalid(self):
        g = Answers(TokenFixture(), list(range(11)), [151645])
        for seq in [[],[151645],[45425],[15,15,151645],[16,16,151645],[45425,15,151645]]:
            with self.assertRaises(ValueError):
                g.answer(seq)
        self.assertEqual(g.answer([16,15,151645]), '10')

    def test_interface(self):
        index = {'a':{}}
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)/'test.jsonl'
            with p.open('w') as f:
                for i in range(512):
                    key = str(i)
                    index['a'][key] = (dict(case_id=str(i//2),sentence_ids=[0,1],
                                            version='corrected' if i%2 else 'error'),0)
                    print(json.dumps(dict(request_id=key,model='fixture',protocol='constrained',
                                          raw_output='NONE' if i%2 else '0',finish_reason='stop')),file=f)
            a = evaluate(index,{'a':p})[0]['a']
            self.assertEqual(a['strict']['paired_correct'],256)
            self.assertEqual(a['strict'],a['first_line'])
