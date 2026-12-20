"""Non-256 denominators and offline reconstruction regression checks."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from evaluation.paired_inputs import diagnostics, split_catalog, ROOT, SPLITS
from evaluation.submission import evaluate, export


class SplitTests(unittest.TestCase):
    def test_small_denominator(self):
        # Forward pass, reverse pass, tie, all-zero, invalid repair.
        cases = [([100, 5], [0, 0]), ([0, 2], [99, 0]), ([50, 50], [0, 0]),
                 ([0, 0], [0, 0]), ([100, 0], None)]
        tasks, rows = {}, []
        for i, pair in enumerate(cases):
            for v, values in zip(('error', 'corrected'), pair):
                rid = f'{len(rows):064x}'
                tasks[rid] = (dict(case_id=str(i), version=v, display_ids=[1, 2],
                                   sentence_ids=[0, 1], output_format='object'), 0)
                rows.append(dict(request_id=rid, model='fixture', protocol='json_schema',
                                 raw_output=json.dumps(dict(enumerate(values, 1))) if values else '',
                                 finish_reason='stop' if values else 'error'))
        with TemporaryDirectory() as tmp:
            path = Path(tmp)/'scores.jsonl'
            path.write_text(''.join(json.dumps(r)+'\n' for r in rows))
            report, records = evaluate({'b1': tasks}, {'b1': path})
        b = report['b1']
        self.assertEqual((b['valid_pairs'], b['missing_pairs']), (4, 1))
        self.assertEqual(b['psr']['rate'], 1/5)
        self.assertEqual(b['coverage'], 1/5)
        self.assertEqual(b['normalized']['coverage'], 1/4)
        self.assertNotIn('comparable_of_256', b)
        f = diagnostics(records)
        self.assertEqual((f['any_suspicion'], f['unique_target'], f['psr_pass'],
                          f['reverse_pass'], f['reverse_rate']), (3, 1, 1, 1, 1/5))

    def test_bad_source(self):
        with TemporaryDirectory() as folder:
            path = Path(folder)
            with self.assertRaisesRegex(ValueError, 'Missing'):
                split_catalog('test', path)
            (path/SPLITS['test'][2]).write_text('incorrect')
            with self.assertRaisesRegex(ValueError, 'SHA-256'):
                split_catalog('test', path)

    def test_frozen_splits_when_available(self):
        directory = ROOT/'local/upstream/MEDEC/MEDEC-MS'
        if not all((directory/v[2]).is_file() for v in SPLITS.values()):
            self.skipTest('Run scripts/download_data.py --split all to verify six files')
        with TemporaryDirectory() as folder:
            for split in SPLITS:
                out = Path(folder)/split
                export(split_catalog(split, directory), out)
                for name in ('a.jsonl', 'b1.jsonl'):
                    self.assertEqual((out/name).read_bytes(),
                                     (ROOT/'data/MEDEC-MS-Paired'/split/name).read_bytes())
