from pathlib import Path
from fractions import Fraction
import json,sys,unittest
R=Path(__file__).resolve().parents[1];sys.path.insert(0,str(R))
from evaluation.metrics import *
from evaluation.legacy.b1_fix.core import parse,check_parser
from evaluation.legacy.a_scoring_audit.common import parse_a_strict,parse_a_firstline

class MetricTests(unittest.TestCase):
 def test_psr(self):
    for e,c,ok in [([0,0],[0,0],False),([8,8],[0,0],False),
                   ([9,0],[9,0],False),([9,0],[0,9],False),
                   ([9,0],[0,10],False),([9,0],[0,8],True),
                   ([9,0],[0,0],True)]:
        self.assertEqual(separates(e,c,0),ok)
    for m in ['7b','32b']:
        data=[json.loads(x) for x in (R/'results/records/b1_fix_scores.jsonl').read_text().splitlines()]
        rows=[r for r in data if r['model']==m]
        self.assertEqual(paired_separation(rows,256)['passed'],threshold_oracle(rows)['feasible'])

 def test_original_parser(self):check_parser()
 def test_ascii_and_firstline_boundaries(self):
  self.assertEqual(parse_a_strict('0',[0],True,False)[0],'0')
  for s in ['１２','1٢','00','+0','NONE explanation']:
   self.assertIsNone(parse_a_strict(s,[0,12],True,False)[0])
  for boundary in ['\n','\r\n']:
   self.assertEqual(parse_a_firstline('0'+boundary+'reason',[0],False)[0],'0')
  for boundary in ['\r','\v','\f','\u0085','\u2028','\u2029']:
   self.assertIsNone(parse_a_firstline('0'+boundary+'reason',[0],True)[0])
  self.assertIsNone(parse_a_firstline('0',[0],False)[0])
 def test_one_based_display_mapping(self):
  mappings=json.loads((R/'data/b1_id_mappings.json').read_text())
  self.assertEqual(len({x['case_id'] for x in mappings}),256)
  for m in mappings:
   self.assertEqual(m['sentence_ids'],list(range(len(m['display_ids']))))
   self.assertEqual(m['display_ids'],list(range(1,len(m['display_ids'])+1)))
   self.assertEqual(m['display_to_original'],{str(i+1):i for i in m['sentence_ids']})
 def test_zero_is_not_uniform(self):
  r=dict(target=0,error_scores=[10,0],corrected_scores=[0,0])
  s=normalized([r]);self.assertEqual(s['comparable_pairs'],0);self.assertEqual(s['states']['nonzero_to_zero'],1)
 def test_relative_unchanged_despite_score_drop(self):
  s=normalized([dict(target=1,error_scores=[0,100],corrected_scores=[0,85])])
  self.assertEqual(s['same'],1);self.assertEqual(s['raw_down_weight_not_down'],1)
 def test_ties(self):
  self.assertEqual(midrank([0,50,50],1),1.5)
  self.assertEqual(auc([0,100],[0,100]),.5)
 def test_direction_exact(self):
  s=normalized([dict(target=0,error_scores=[1,2],corrected_scores=[2,4])]);self.assertEqual(s['same'],1)
 def test_pair_denominator_and_invalid(self):
  r=[dict(model='m',case_id='c',version='error',target=0,strict='0'),dict(model='m',case_id='c',version='corrected',target=0,strict=None)]
  z=paired_detection(r,'strict')['m'];self.assertEqual(z['paired_accuracy'],0);self.assertEqual(z['invalid'],1);self.assertEqual(z['persistence_denominator'],1)
 def test_duplicate_and_missing(self):
  r=dict(model='m',case_id='c',version='error',target=0,strict='0')
  with self.assertRaises(ValueError):paired_detection([r,r],'strict')
  with self.assertRaises(ValueError):paired_detection([r],'strict')
 def test_bool_scores_rejected(self):
  with self.assertRaises(ValueError):normalized([dict(target=0,error_scores=[True],corrected_scores=[0])])
 def test_oracle_retro_rule(self):
  a=dict(target=1,error_scores=[0,100],corrected_scores=[0,85]);b=dict(target=1,error_scores=[0,50],corrected_scores=[0,50])
  z=threshold_oracle([a,b]);self.assertEqual(z['feasible'],1);self.assertEqual(z['best_global_unique'],1)
 def test_historical_points(self):
  a=[json.loads(x) for x in (R/'results/records/a_detection.jsonl').read_text().splitlines()]
  self.assertEqual(paired_detection(a,'first_line')['32b']['localization'],159)
  s=[json.loads(x) for x in (R/'results/records/b1_fix_scores.jsonl').read_text().splitlines()]
  for m,n,oracle in [('7b',130,23),('32b',152,60)]:
   rows=[r for r in s if r['model']==m];self.assertEqual(normalized(rows)['comparable_pairs'],n);self.assertEqual(threshold_oracle(rows)['feasible'],oracle)
if __name__=='__main__':unittest.main()
