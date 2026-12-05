import copy
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from streamlit.testing.v1 import AppTest

ROOT=Path(__file__).resolve().parents[1]
DATA=json.loads((ROOT/'data/learning_data.json').read_text())
PAGES=['home','journey','read','people','connections','coverage','timeline','places','words','quiz','progress','sources']

class AppTests(unittest.TestCase):
    def app(self,page='home',lang='English',**state):
        at=AppTest.from_file(str(ROOT/'app.py'),default_timeout=45)
        for key,value in {'page':page,'language':lang,**state}.items():at.session_state[key]=value
        at.run();self.clean(at);return at

    def clean(self,at):
        self.assertEqual([str(e.value) for e in at.exception],[])
        self.assertEqual(len(at.get('doc_string')),0)
        self.assertFalse(any('DeltaGenerator' in str(m.value) for m in at.markdown))

    def test_all_routes_both_languages(self):
        for lang in ['English','Монгол']:
            for page in PAGES:
                with self.subTest(lang=lang,page=page):self.app(page,lang)

    def test_all_chapters_and_contexts(self):
        for cid in range(1,13):
            with self.subTest(cid=cid):
                at=self.app('read',chapter_id=cid)
                self.assertIn('Understand the turning point',[e.label for e in at.expander])

    def test_home_starts_guided_path(self):
        at=self.app();at.button(key='home_reading_action').click().run();self.clean(at)
        self.assertEqual(at.session_state['page'],'journey')

    def test_guided_steps_and_language(self):
        at=self.app('journey')
        for step in range(5):
            at.radio(key='journey_step_1__en').set_value(step).run();self.clean(at)
        at.selectbox(key='language').select('Монгол').run();self.clean(at)
        self.assertEqual(at.radio(key='journey_step_1__mn').value,4)
        at.button(key='journey_mark_1').click().run();self.clean(at)
        self.assertIn(1,at.session_state['learning']['completed'])

    def test_full_quiz_mixing_language_and_mistake_review(self):
        at=self.app('quiz')
        questions=DATA['chapters'][0]['quiz']
        for q in questions:
            value=q['correct'] if q['id']!='c1q1' else (q['correct']+1)%4
            at.radio(key='answer_'+q['id']+'__en').set_value(value).run()
        at.button(key='mix_1').click().run();self.clean(at)
        self.assertEqual(at.radio(key='answer_c1q1__en').value,(questions[0]['correct']+1)%4)
        at.selectbox(key='language').select('Монгол').run();self.clean(at)
        at.button(key='check_quiz_1').click().run();self.clean(at)
        self.assertEqual(at.session_state['learning']['quiz']['1']['score'],5)
        at.radio(key='quiz_mode_1__mn').set_value('mistakes').run();self.clean(at)
        at.radio(key='review_c1q1__mn').set_value(questions[0]['correct']).run()
        at.button(key='check_review_1').click().run();self.clean(at)
        self.assertEqual(at.session_state['learning']['quiz']['1']['score'],5)
        self.assertIn('c1q1',at.session_state['learning']['reviewed'])

    def test_place_map_returns_to_same_guided_step(self):
        at=self.app('journey',journey_step_1=2)
        next(b for b in at.button if b.label=='Explore the place map').click().run();self.clean(at)
        self.assertEqual(at.session_state['page'],'places')
        at.button(key='places_back_journey').click().run();self.clean(at)
        self.assertEqual(at.session_state['page'],'journey')
        self.assertEqual(at.radio(key='journey_step_1__en').value,2)

    def test_partial_import_can_finish_new_questions(self):
        qs=DATA['chapters'][0]['quiz'];answers={q['id']:q['correct'] for q in qs[:3]}
        p={'app':DATA['app_id'],'version':2,'completed':[],'quiz':{'1':{'answers':answers,'score':3,'total':6,'complete':False}},'reviewed':[]}
        at=self.app('quiz',learning=p)
        # An imported answer remains editable, then the expanded quiz can be completed.
        at.radio(key='answer_c1q1__en').set_value((qs[0]['correct']+1)%4).run()
        self.assertEqual(at.radio(key='answer_c1q1__en').value,(qs[0]['correct']+1)%4)
        for q in qs[3:]:at.radio(key='answer_'+q['id']+'__en').set_value(q['correct']).run()
        at.button(key='check_quiz_1').click().run();self.clean(at)
        self.assertTrue(at.session_state['learning']['quiz']['1']['complete'])
        self.assertEqual(at.session_state['learning']['quiz']['1']['score'],5)

    def test_reading_settings_survive_page_and_language(self):
        at=self.app('read')
        at.selectbox(key='reader_size__en').select(22).run()
        at.selectbox(key='language').select('Монгол').run();self.clean(at)
        self.assertEqual(at.selectbox(key='reader_size__mn').value,22)
        at.radio(key='reader_focus__mn').set_value('focus').run();self.clean(at)
        self.assertTrue(any(b.key=='exit_reading_focus' for b in at.button))
        at.button(key='exit_reading_focus').click().run();self.clean(at)
        self.assertEqual(at.radio(key='reader_focus__mn').value,'regular')

    def test_empty_heatmap_filter(self):
        at=self.app('coverage')
        at.text_input(key='coverage_search_en').input('not-a-real-person').run();self.clean(at)
        self.assertTrue(any('No profiles' in i.value for i in at.info))

    def test_single_file_in_empty_directory(self):
        with tempfile.TemporaryDirectory() as folder:
            target=Path(folder)/'app.py';shutil.copy2(ROOT/'app.py',target)
            at=AppTest.from_file(str(target),default_timeout=45).run();self.clean(at)
            self.assertEqual(at.metric[3].value,'72')

if __name__=='__main__':unittest.main(verbosity=2)
