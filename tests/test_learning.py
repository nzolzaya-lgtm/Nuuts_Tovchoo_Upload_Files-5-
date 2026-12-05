import ast
import base64
import copy
import hashlib
import json
from pathlib import Path
import sys
import unittest
import zipfile

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from model import (chapter_of,search_people,chapter_relationships,graph_positions,empty_progress,validate_progress,
                   quiz_result,score_quiz,merge_progress,ordered_quiz,missed_questions,chapter_links,selected_person)
DATA=json.loads((ROOT/'data/learning_data.json').read_text())
IMAGES=json.loads((ROOT/'data/image_bytes.json').read_text())

class ContentTests(unittest.TestCase):
    def test_original_content_and_images_preserved(self):
        expected=json.loads((ROOT/'data/original_fingerprints.json').read_text())
        projections={
            'stories':{str(c['id']):c['story'] for c in DATA['chapters']},
            'original_quiz':{q['id']:q for c in DATA['chapters'] for q in c['quiz'] if q['id'] in expected['original_quiz_ids']},
            'image_bytes':IMAGES,
            **{key:DATA[key] for key in ['people','relationships','places','glossary','sources','images','chapter_pdf_pages']},
        }
        for key,value in projections.items():
            digest=hashlib.sha256(json.dumps(value,ensure_ascii=False,sort_keys=True,separators=(',',':')).encode()).hexdigest()
            with self.subTest(collection=key):self.assertEqual(digest,expected['sha256'][key])

    def test_bilingual_content_and_section_ranges(self):
        ids=set()
        for c in DATA['chapters']:
            self.assertEqual(len(c['quiz']),6)
            self.assertEqual(len(c['story']),4)
            for key in ['before','focus','after']:
                for lang in ['en','mn']:self.assertGreater(len(c['context'][key][lang]),100)
            for q in c['quiz']:
                self.assertNotIn(q['id'],ids);ids.add(q['id'])
                self.assertEqual(len(q['options']['en']),len(q['options']['mn']))
                self.assertEqual(len(set(q['options']['en'])),4)
                self.assertTrue(0<=q['correct']<4)
                self.assertTrue(c['sections'][0]<=q['sections'][0]<=q['sections'][1]<=c['sections'][1])
        self.assertEqual(len(ids),72)

    def test_each_profile_has_decodable_picture(self):
        self.assertEqual(len(DATA['people']),26)
        for p in DATA['people']:
            payload=base64.b64decode(IMAGES[p['image_id']],validate=True)
            self.assertGreater(len(payload),1000)
            self.assertIn(p['image_id'],DATA['images'])

    def test_section_navigation_covers_282(self):
        self.assertEqual([chapter_of(s) for s in [1,68,69,281,282]],[1,1,2,12,12])
        for invalid in [0,283,True,1.5,'1']:
            with self.assertRaises(ValueError):chapter_of(invalid)

    def test_curated_heatmap_matches_all_profile_links(self):
        people,chapters,z=chapter_links(DATA)
        self.assertEqual((len(people),len(chapters)),(26,12))
        self.assertEqual(sum(map(sum,z)),sum(len(set(p['chapters'])) for p in people))
        for i,p in enumerate(people):
            for j,c in enumerate(chapters):self.assertEqual(z[i][j],int(c['id'] in p['chapters']))
        a,b,z=chapter_links(DATA,['chinggis'],[1])
        self.assertEqual((len(a),len(b),z),(1,1,[[1]]))

    def test_search_alias_and_empty(self):
        self.assertTrue(any(p['id']=='chinggis' for p in search_people(DATA['people'],'Temujin')))
        self.assertEqual(search_people(DATA['people'],'not-a-person'),[])

    def test_layout_determinism_and_cycle(self):
        ids=['a','b','c'];edges=[{'source':'a','target':'b','type':'parent'}]
        self.assertEqual(graph_positions(ids,edges),graph_positions(list(reversed(ids)),edges))
        self.assertLess(graph_positions(ids,edges,True)['b'][1],graph_positions(ids,edges,True)['a'][1])
        with self.assertRaises(ValueError):graph_positions(['a','b'],edges+[{'source':'b','target':'a','type':'parent'}],True)

class ProgressTests(unittest.TestCase):
    def setUp(self):self.questions=DATA['chapters'][0]['quiz']
    def test_full_quiz_and_recomputed_score(self):
        answers={q['id']:q['correct'] for q in self.questions}
        p=empty_progress();p['quiz']['1']={'answers':answers,'score':999,'complete':False}
        r=validate_progress(json.dumps(p),DATA)['quiz']['1']
        self.assertEqual(r['score'],6);self.assertTrue(r['complete'])

    def test_legacy_three_answer_progress_migrates_as_partial(self):
        old={'app':DATA['app_id'],'version':1,'completed':[2,1,2],'quiz':{'1':{'answers':{q['id']:q['correct'] for q in self.questions[:3]},'score':999}}}
        result=validate_progress(json.dumps(old),DATA)
        self.assertEqual(result['version'],2);self.assertEqual(result['completed'],[1,2])
        self.assertEqual(result['quiz']['1']['score'],3);self.assertFalse(result['quiz']['1']['complete'])

    def test_unknown_fields_bad_indices_and_types_rejected(self):
        for version in [True,3,'2']:
            p=empty_progress();p['version']=version
            with self.assertRaises(ValueError):validate_progress(json.dumps(p),DATA)
        for answer in [True,-1,4,None,'1']:
            p=empty_progress();p['quiz']['1']={'answers':{'c1q1':answer}}
            with self.assertRaises(ValueError):validate_progress(json.dumps(p),DATA)
        for field,value in [('completed',[True]),('completed',[13]),('quiz',{'99':{'answers':{}}}),('reviewed',['missing'])]:
            p=empty_progress();p[field]=value
            with self.assertRaises(ValueError):validate_progress(json.dumps(p),DATA)

    def test_malformed_and_large_json(self):
        for content in [b'x',b'\xff',b'['*2000,b'x'*100001]:
            with self.assertRaises(ValueError):validate_progress(content,DATA)

    def test_merge_keeps_current_attempt_and_unions_reading(self):
        current=empty_progress();saved=empty_progress()
        current['completed']=[1];saved['completed']=[2]
        current['quiz']['1']=quiz_result(self.questions,{self.questions[0]['id']:0})
        saved['quiz']['1']=quiz_result(self.questions,{self.questions[0]['id']:1})
        merged=merge_progress(current,saved,DATA)
        self.assertEqual(merged['completed'],[1,2]);self.assertEqual(merged['quiz']['1']['answers'],current['quiz']['1']['answers'])

    def test_shuffle_preserves_original_option_ids(self):
        a=ordered_quiz(self.questions,0);b=ordered_quiz(self.questions,1)
        self.assertNotEqual([(q['id'],o) for q,o in a],[(q['id'],o) for q,o in b])
        self.assertEqual({q['id'] for q,o in a},{q['id'] for q in self.questions})
        for q,options in a:self.assertEqual(sorted(options),[0,1,2,3])
        self.assertEqual([(q['id'],o) for q,o in a],[(q['id'],o) for q,o in ordered_quiz(self.questions,0)])

    def test_mistakes_and_review_do_not_change_full_score(self):
        answers={q['id']:q['correct'] for q in self.questions};answers['c1q1']=(answers['c1q1']+1)%4
        p=empty_progress();p['quiz']['1']=quiz_result(self.questions,answers)
        self.assertEqual([q['id'] for q in missed_questions(self.questions,p,1)],['c1q1'])
        p['reviewed']=['c1q1'];r=validate_progress(json.dumps(p),DATA)
        self.assertEqual(r['quiz']['1']['score'],5);self.assertEqual(r['reviewed'],['c1q1'])

    def test_required_all_answers(self):
        with self.assertRaises(ValueError):score_quiz(self.questions,{})

    def test_graph_selection_is_validated(self):
        self.assertEqual(selected_person({'selection':{'points':[{'customdata':'chinggis'}]}},['chinggis']),'chinggis')
        self.assertEqual(selected_person({'selection':{'points':[{'customdata':['chinggis']}]}},['chinggis']),'chinggis')
        for event in [None,{}, {'selection':None},{'selection':{'points':None}},{'selection':{'points':[None]}},{'selection':{'points':[{'customdata':'missing'}]}}]:
            self.assertIsNone(selected_person(event,['chinggis']))

if __name__=='__main__':unittest.main(verbosity=2)
