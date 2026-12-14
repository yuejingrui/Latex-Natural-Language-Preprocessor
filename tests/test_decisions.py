from unittest import TestCase
from matching.candidates import retrieve
from matching.decisions import decide, merge, resolve_paths
from matching.features import extract
from matching.inputs import project
from matching.payload import request
import json


def block(key, text, role='conclusion'):
    return dict(id=key, role=role, text=text, features=extract(text), sentence='main')


def binder(key, name, typ='Entity'):
    return dict(id=key, name=name, type=typ, role='declaration', is_proposition=False)


def letter(key, expr, head, refs, within=None, bound=None, child=None):
    path = 'goal.'+key
    return dict(id=key, kind='forall' if bound else 'atom', text=expr, role='conclusion',
                subtree=dict(head=head, references=refs), scope=refs, within=within,
                occurrences=[dict(node_id=path)], subtree_node_id=path, binders=[bound] if bound else [],
                body_root=child, body_formula=child)


def sample(sentences, nodes, variables=()):
    outer = [dict(binder=binder(x,x), type_tree=dict(references=[])) for x in variables]
    roots = [b['id'] for b in nodes if b['within'] is None]
    rels = [dict(id='root', kind='and', args=roots, within=None)] if len(roots)>1 else []
    raw = dict(view='original', root='root' if rels else roots[0], external_components=outer,
               formula=' and '.join(roots), blocks=nodes, relations=rels)
    return dict(active='original', views={'original':project(raw)},
                nl=dict(blocks=sentences,relations=[],warnings=[],prefixes={}))


def row(blocks, targets):
    return dict(blocks=blocks, targets=targets, status='matched', reason='可对照', remaining='')


class ProgramTests(TestCase):
    def test_formula_and_competitors(self):
        line=block('clause', 'u ≠ v')
        atom=letter('V', 'u ≠ v', 'Ne', ['u','v'])
        case=sample([line],[atom],['u','v'])
        fixed=decide(case,retrieve(case))
        self.assertEqual(fixed[0]['targets'], ['V'])
        self.assertIsNone(request(case,retrieve(case),fixed))
        case=sample([line],[atom,letter('W', 'u ≠ v', 'Ne', ['u','v'])],['u','v'])
        self.assertFalse(decide(case,retrieve(case)))

    def test_relation_keeps_order(self):
        line=block('rel', r'If u is \psi-conjugate to v,','condition')
        for expr, expected in [('Conjugate ψ u v',True),('Conjugate ψ v u',False),
                               ('Conjugate ψ u u',False),('Conjugate ψ (g u) v',False)]:
            atom=letter('T',expr,'Theory.Conjugate',['ψ','u','v'])
            case=sample([line],[atom],['ψ','u','v'])
            self.assertEqual(bool(decide(case,retrieve(case))),expected,expr)

    def test_negation_is_not_positive(self):
        for expr in ['NotClosed u','LocallyClosed u','ClosedUnderAddition u']:
            case=sample([block('clause','u is closed')],[letter('V',expr,expr.split()[0],['u'])],['u'])
            self.assertFalse(decide(case,retrieve(case)),expr)

    def test_extra_operand_or_compound_adjective_not_fixed(self):
        for expr, head in [('IsClosedOver ⇑u','IsClosedOver'),('IsClosed v u','IsClosed'),
                           ('Open u','Closed'), ('Closed2 u','Closed2'),('ClosedUnder ⇑u','ClosedUnder')]:
            with self.subTest(expr=expr):
                case=sample([block('b','u is closed')],[letter('V',expr,head,['v','u'])],['u','v'])
                self.assertFalse(decide(case,retrieve(case)))

    def test_unary_coercion(self):
        for expr in ['IsClosed u', 'IsClosed ⇑u', 'Root.IsClosed ↑u']:
            case=sample([block('x','u is closed')],[letter('V',expr,'Root.IsClosed',['u'])],['u'])
            self.assertEqual(decide(case,retrieve(case))[0]['targets'],['V'])

    def test_duplicated_binder_names(self):
        case=sample([block('x','u is closed')],[
            letter('P','all','',[],bound=binder('left','u'),child='Q'),
            letter('Q','Closed u','Closed',['left'],'P'),
            letter('R','all','',[],bound=binder('right','u'),child='S'),
            letter('S','Other u','Other',['right'],'R')])
        self.assertFalse(decide(case,retrieve(case)))

    def test_sibling_local_is_out_of_scope(self):
        with self.assertRaisesRegex(ValueError,'作用域'):
            sample([block('x','u is closed')],[
                letter('P','all','',[],bound=binder('local','u'),child='Q'),
                letter('Q','Closed u','Closed',['local'],'P'),
                letter('Outside','Open u','Open',['local'])])

    def test_direct_body_and_attachment(self):
        nodes = [letter('H','all','',[],bound=binder('var','w'),child='Z'),
                 letter('Z','Even w','Even',['var'],'H')]
        rel=dict(id='link',kind=None,args=['Z'],within='H')
        raw=dict(view='original',external_components=[],blocks=nodes,relations=[rel],formula='H',root='H')
        self.assertEqual(project(raw)['catalog']['H']['units'],['^H','Z'])
        rel['args']=['H']
        with self.assertRaisesRegex(ValueError,'不可达'):
            project(raw)

    def test_arrow_no_separator(self):
        self.assertIn('L',extract(r'k:J\toL')['symbols'])

    def test_index_base_only_affects_retrieval(self):
        case=sample([block('s','g_j is odd')],[letter('Goal','Odd (g j)','Odd',['g','j'])],['g','j'])
        results=retrieve(case)
        hit=next(x for x in results['s']['ranked'] if x['key']=='Goal')
        self.assertEqual(hit['shared']['index_bases'],['g'])
        self.assertFalse(decide(case,results))

    def test_header_with_property_branches(self):
        head=letter('T','all','',[],bound=binder('local','w'),child='both')
        kids=[letter('R','Even w','Even',['local'],'T'),letter('S','Small w','Small',['local'],'T')]
        rel=dict(id='both',kind='and',within='T',args=['R','S'])
        raw=dict(view='original',external_components=[],blocks=[head,*kids],relations=[rel],root='T',formula='T')
        nl=dict(blocks=[block('u','Every even w'),block('v','is small')],
                relations=[dict(id='desc',kind=None,within='u',args=['v'])])
        case=dict(active='original',views={'original':project(raw)},nl=nl)
        hints=retrieve(case)
        combos=[r['targets'] for r in hints['u']['combinations']]
        self.assertIn(['^T','R'],combos)
        self.assertNotIn(['^T','R','S'],combos)
        self.assertEqual(hints['u']['attached'],['v'])

    def test_header_does_not_claim_body_variables(self):
        parent=letter('B','all','', ['q'], bound=binder('w','w'), child='Z')
        atom=letter('Z','q = w','Eq',['q','w'],'B')
        c=sample([block('s','q = w')],[parent,atom],['q'])
        hits={r['key']:r for r in retrieve(c)['s']['ranked']}
        self.assertNotIn('q',hits['^B']['shared'].get('symbols',[]))
        self.assertIn('q',hits['B']['shared']['symbols'])
        self.assertNotIn('Z',c['views']['original']['catalog']['B']['features']['symbols'])


class ValidationTests(TestCase):
    def setUp(self):
        self.case=sample([block('x','any w'),block('y','w is even')],
                         [letter('Top','all','',[],bound=binder('w','w'),child='Leaf'),
                          letter('Leaf','Even w','Even',['w'],'Top')])

    def test_shared_and_distinct(self):
        joined,errors=merge(self.case,[],{'matches':[row(['x','y'],['Top'])]})
        self.assertFalse(errors)
        located=resolve_paths(self.case,joined)
        self.assertCountEqual(located[0]['locations'][0]['units'],['^Top','Leaf'])
        split,errors=merge(self.case,[],{'matches':[row(['x'],['^Top']),row(['y'],['Leaf'])]})
        self.assertFalse(errors)
        self.assertEqual(len(split),2)

    def test_partial_overlap_does_not_remove_independent_matched_row(self):
        for primary,secondary in [('Top','Leaf'),('Leaf','Top'),('Top','^Top')]:
            definite=row(['x'],[primary])
            tentative=dict(row(['y'],[secondary]),status='partial',remaining='missing property')
            for reply in [[definite,tentative],[tentative,definite]]:
                out,errors=merge(self.case,[],dict(matches=reply))
                self.assertFalse(errors)
                self.assertEqual(out[0]['targets'],[primary])
                self.assertEqual(out[1]['status'],'undetermined')
                self.assertEqual(out[1]['targets'],[])
                self.assertEqual(out[1]['disputed']['targets'],[secondary])
                self.assertEqual(out[1]['disputed']['remaining'],'missing property')

    def test_equal_partial_conflict_remains_unresolved(self):
        lines=[dict(row([key],[target]),status='partial',remaining='uncertain')
               for key,target in [('x','Top'),('y','Leaf')]]
        out,errors=merge(self.case,[],dict(matches=lines))
        self.assertTrue(errors)
        self.assertTrue(all(r['status']=='undetermined' for r in out))

    def test_duplicate_or_cross_coverage(self):
        for rows in ([row(['x'],['Top']),row(['y'],['Leaf'])],
                     [row(['x','y'],['^Top','Top'])],
                     [row(['x'],['Leaf']),row(['x'],['Top'])],
                     [row(['x'],['absent'])]):
            actual,errors=merge(self.case,[],{'matches':rows})
            self.assertTrue(errors)
            self.assertEqual([r['status'] for r in actual],['undetermined','undetermined'])

    def test_program_cannot_be_overwritten(self):
        locked=dict(row(['y'],['Leaf']),by='program')
        actual,errors=merge(self.case,[locked],{'matches':[row(['y'],['Top']),row(['x'],['Leaf'])]})
        self.assertTrue(errors)
        self.assertEqual(actual[1],locked)
        self.assertEqual(actual[0]['status'],'undetermined')
        payload=json.loads(request(self.case,retrieve(self.case),[locked])['files'])
        self.assertEqual(payload['pending'],['x'])
        self.assertNotIn('analysis',payload)

    def test_partial_requires_reason(self):
        bad=dict(row(['x'],['Top']),status='partial')
        out,errors=merge(self.case,[],{'matches':[bad]})
        self.assertTrue(errors)
        self.assertEqual(out[0]['status'],'undetermined')

    def test_two_separate_rows_can_reference_the_same_member(self):
        reply=[dict(row([k],['Leaf']),status='partial',remaining='Missing inner detail') for k in ('x','y')]
        out,errors=merge(self.case,[],dict(matches=reply))
        self.assertFalse(errors)
        for r in resolve_paths(self.case,out):
            self.assertTrue(r['locations'][0]['shared'])
            self.assertEqual(r['locations'][0]['paths'],['goal.Leaf'])
            self.assertEqual(r['status'],'partial')

    def test_one_invalid_row_does_not_erase_unrelated_evidence(self):
        reply=[row(['x'],['unknown']),row(['y'],['Leaf'])]
        out,errors=merge(self.case,[],dict(matches=reply))
        self.assertTrue(errors)
        self.assertEqual(out[0]['status'],'undetermined')
        self.assertEqual(out[1]['targets'],['Leaf'])

    def test_text_request_excludes_external_metadata(self):
        self.case.update(id='private-item',input_hashes={'private-path':'unavailable'},
                         analysis={'answers':['secret-result']})
        self.case['nl']['blocks'][0]['annotation']='arbitrary-comment'
        hints=retrieve(self.case)
        body=request(self.case,hints,[])['files']
        for marker in ('private-item','private-path','secret-result','arbitrary-comment'):
            self.assertNotIn(marker,body)
        self.assertEqual(set(json.loads(body)['catalog']),{'Top','^Top','Leaf'})

    def test_model_can_choose_outside_the_shortlist(self):
        options=[letter('T'+str(i),'Red u','Red',['u']) for i in range(10)]
        case=sample([block('sentence','red objects on u')],options,['u'])
        hints=retrieve(case)
        payload=json.loads(request(case,hints,[])['files'])
        key=next(k for k in payload['catalog'] if k not in payload['shortlist']['sentence']['top'] and k!='u')
        rows,errors=merge(case,[],dict(matches=[row(['sentence'],[key])]))
        self.assertFalse(errors)
        self.assertEqual(rows[0]['targets'],[key])
