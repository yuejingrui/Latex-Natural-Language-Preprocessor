from unittest import TestCase
from test_decisions import block, letter, sample, row
from stability import compare_intervals


def segmented(intervals, decisions):
    parts = [dict(block(k,'x'),span=span) for k,span in intervals]
    case = sample(parts,[letter('U','odd x','Odd',['x']),letter('V','unique x','Unique',['x'])],['x'])
    case['id'] = 'example'
    case['nl']['source'] = 'abcde'
    return dict(case=case,matches=decisions)


class IntervalTests(TestCase):
    def setUp(self):
        self.single = segmented([('left',[0,5])], [row(['left'],['U','V'])])
        self.split = segmented([('first',[0,1]),('last',[1,5])],
                               [row(['first'],['V']),row(['last'],['U'])])

    def test_split_and_states(self):
        self.split['matches'][0]['status']='partial'
        [check] = compare_intervals(self.single, self.split)
        self.assertEqual(check['shape'],'1:2')
        self.assertEqual(check['comparison'],'identical')
        self.assertFalse(check['fully_matched'])
        self.assertFalse(check['same_states'])

    def test_combination_is_not_duplicate_agreement(self):
        grouped=segmented([('head',[0,1]),('tail',[1,5])],[row(['head','tail'],['V','U'])])
        results=compare_intervals(self.split,grouped)
        self.assertEqual([x['comparison'] for x in results],['crossing','crossing'])

    def test_no_target_counted_as_agreement(self):
        self.single['matches'][0].update(status='undetermined',targets=[])
        [check] = compare_intervals(self.single,self.single)
        self.assertEqual(check['comparison'],'empty')

    def test_different_source(self):
        self.split['case']['nl']['source']='xxxxx'
        with self.assertRaises(ValueError):
            compare_intervals(self.single,self.split)
