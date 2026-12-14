import unittest
from matching.features import extract, small_formula
from matching.inputs import natural


class SurfaceTests(unittest.TestCase):
    def test_literal_and_subscript(self):
        self.assertEqual(extract(r'\psi(z_2) = z₂')['symbols'], ['z2', 'ψ'])
        self.assertEqual(small_formula(r'if u_2 \neq v.'), 'u2≠v')
        self.assertIsNone(small_formula('not u_2 = v'))
        self.assertIsNone(small_formula('x = y for every y'))

    def test_list_marker_and_clause(self):
        f = extract('(d) There exists a linear map on K.', ['a linear map'])
        self.assertNotIn('a', f['symbols'])
        self.assertNotIn('d', f['symbols'])
        self.assertNotIn('condition', extract('if and only if P(z)')['cues'])
        self.assertIn('condition', extract('if P(z)')['cues'])

    def test_grouped_formula(self):
        self.assertIn('W(u,v) = 0', extract('W(u,v) = 0, and u > 0')['formulas'])

    def test_source_offsets(self):
        raw = {'sentences':[{'id':'s', 'prefix':'So ', 'blocks':[
            {'id':'k','role':'conclusion','text':'ℤ ≠ ∅.'}]}]}
        src = 'So\r\n ℤ  ≠ ∅.'
        block = natural(raw, src)['blocks'][0]
        lo, hi = block['source_span']
        self.assertEqual(src[lo:hi], 'ℤ  ≠ ∅.')
        with self.assertRaises(ValueError):
            natural(raw, 'So ℤ = ∅.')
