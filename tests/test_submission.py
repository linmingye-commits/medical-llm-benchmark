"""Synthetic fixtures exercise the public API without clinical data or a GPU."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evaluation.submission import export, evaluate, frozen
from evaluation.benchmark import measures, intervals


class SubmissionTests(unittest.TestCase):
    def setUp(self):
        tmp = TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.d = Path(tmp.name)
        self.index = {'a': {}, 'b1': {}}
        self.files = {k: self.d/k for k in self.index}
        self.rows = {'a': [], 'b1': []}
        for track in self.index:
            for i in range(512):
                key = f'{i + (512 if track=="b1" else 0):064x}'
                task = dict(case_id=str(i//2), version='corrected' if i%2 else 'error',
                            sentence_ids=[0,1], display_ids=[1,2], user='example', output_format='object')
                self.index[track][key] = (task, 0)
                raw = ('NONE' if i%2 else '0') if track=='a' else ('{"1":0,"2":0}' if i%2 else '{"2":0,"1":10}')
                self.rows[track].append(dict(model='external', protocol='free', request_id=key,
                                             raw_output=raw, finish_reason='stop'))

    def run_files(self):
        for k, rows in self.rows.items():
            self.files[k].write_text(''.join(json.dumps(x)+'\n' for x in rows))
        return evaluate(self.index, self.files)

    def test_blind(self):
        export(self.index, self.d/'out')
        for k in self.index:
            rows = (self.d/'out'/f'{k}.jsonl').read_text().splitlines()
            self.assertTrue(all(set(json.loads(x)) == {'request_id','user'} for x in rows))
        with self.assertRaises(FileExistsError):
            export(self.index, self.d/'out')

    def test_reordered_and_zero(self):
        self.rows['b1'].reverse()
        r, _ = self.run_files()
        self.assertEqual(r['a']['strict']['paired_correct'], 256)
        self.assertEqual(r['b1']['raw']['mean_delta'], 10)
        self.assertEqual(r['b1']['normalized']['states']['nonzero_to_zero'], 256)

    def test_bad_submission(self):
        for k in self.rows:
            seq = self.rows[k]
            old = seq.pop()
            with self.assertRaises(ValueError):
                self.run_files()
            seq.append(seq[0])
            with self.assertRaises(ValueError):
                self.run_files()
            for patch in [dict(target=1), dict(model='other'), dict(request_id='foreign'),
                          dict(finish_reason='unknown'), dict(raw_output=5)]:
                seq[-1] = dict(old, **patch)
                with self.assertRaises(ValueError):
                    self.run_files()
            seq[-1] = old
        for x in self.rows['b1']:
            x['model'] = 'other'
        with self.assertRaises(ValueError):
            self.run_files()

    def test_invalid_is_not_zero(self):
        self.rows['a'][0]['raw_output'] = '9999'
        self.rows['a'][2].update(raw_output='0\ntext', finish_reason='length')
        self.rows['b1'][0]['raw_output'] = '{"1":0,"1":0,"2":5}'
        self.rows['b1'][2]['finish_reason'] = 'error'
        r, _ = self.run_files()
        self.assertEqual(r['a']['strict']['invalid'], 2)
        self.assertEqual(r['a']['first_line']['invalid'], 1)
        self.assertEqual(r['b1']['valid_pairs'], 254)
        self.assertEqual(sum(r['b1']['normalized']['states'].values()), 254)

    def test_modified_gold(self):
        path = self.d/'gold.jsonl'
        path.write_text('{}')
        with self.assertRaises(ValueError):
            frozen(path,'0'*64)

    def test_common_and_ties(self):
        self.rows['b1'][1]['raw_output'] = '{"1":5,"2":0}'
        _, records = self.run_files()
        g = measures(records)
        self.assertEqual(g['0']['weight.win'], .5)
        h = {k: dict(v) for k,v in g.items()}
        h['0'].pop('weight.win')
        r = intervals([g,h], 10, 99)
        self.assertEqual(r['weight.win']['n'], 0)
        self.assertIsNone(r['weight.win']['ci95'])
        self.assertEqual(r['raw.drop']['ci95'], [0,0])

    def test_psr_full_denominator(self):
        self.rows['b1'][0]['finish_reason'] = 'error'
        self.rows['b1'][3]['raw_output'] = '{"1":0,"2":10}'
        report, records = self.run_files()
        self.assertEqual(report['b1']['psr'], dict(total=256,passed=254,
                         invalid_pairs=1,rate=254/256))
        ci = intervals([measures(records)], 10, 42)['b1.psr']
        self.assertEqual(ci['n'], 256)
        self.assertEqual(ci['means'], [254/256])
