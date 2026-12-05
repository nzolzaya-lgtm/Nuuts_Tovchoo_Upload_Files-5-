import random
import tempfile
from pathlib import Path
import streamlit.components.v1 as components


@st.cache_resource(show_spinner=False)
def local_save_folder(content):
    folder=Path(tempfile.mkdtemp(prefix='nuuts_browser_save_'))
    (folder/'index.html').write_text(content)
    return str(folder)


def sync_browser_save():
    component=components.declare_component('nuuts_local_progress',path=local_save_folder(SAVE_COMPONENT_HTML))
    event=component(progress=st.session_state['learning'],language=lang,ack=st.session_state.get('_browser_ack',False),
                    key='nuuts_local_save',default=None)
    if not isinstance(event,dict) or not isinstance(event.get('nonce'),str) or event['nonce']==st.session_state.get('_browser_nonce'):
        return
    st.session_state['_browser_nonce']=event['nonce']
    st.session_state['_browser_enabled']=event.get('enabled') is True
    if event.get('type')=='initial':
        if not st.session_state.get('_browser_ack') and event.get('saved') is not None:
            try:
                saved=validate_progress(json.dumps(event['saved'],ensure_ascii=False),DATA)
                st.session_state['learning']=merge_progress(st.session_state['learning'],saved,DATA)
            except (ValueError,TypeError,RecursionError):
                st.session_state['_browser_invalid']=True
        st.session_state['_browser_ack']=True
        st.rerun()
    elif event.get('type')=='unavailable':
        st.session_state['_browser_ack']=True
        st.session_state['_browser_enabled']=False


def open_graph_person(key,valid_ids):
    pid=selected_person(st.session_state.get(key,{}),valid_ids)
    if pid:
        st.session_state.update(page='people',person_id=pid,people_view='profile',reset_person_filters=True,
                                return_to_connections=True)


def context_cards(c):
    with st.expander(t('Understand the turning point','Үйл явдлын утгыг ойлгох'),expanded=True):
        for key,en,mn in [('before','Before this chapter','Энэ бүлгийн өмнө'),('focus','Choices and consequences','Сонголт ба үр дагавар'),('after','What changes next','Цааш юу өөрчлөгдөх вэ?')]:
            st.markdown('**'+t(en,mn)+'**')
            st.write(loc(c['context'][key]))
        st.caption(t('Learning interpretation based on the linked chapter scenes. It is not an additional historical source.','Холбоостой бүлгийн хэсгүүдэд тулгуурласан сургалтын тайлбар. Тусдаа түүхэн эх сурвалж биш.'))
        evidence(c['context']['sections'],c['id'])


def render_reading(c):
    small_card(t('Before you begin','Уншихын өмнө'),loc(c['summary']))
    context_cards(c)
    mode=control('radio',t('Reading view','Унших хэлбэр'),['story','overview'],'reader_mode',format_func=lambda k:t('Full story','Дэлгэрэнгүй түүх') if k=='story' else t('Key ideas','Гол санаа'),horizontal=True)
    if mode=='story':
        for s in c['story']:
            kind={'legend':t('Legend in the text','Эхэд өгүүлсэн домог'),'narrative':t('The narrative','Өгүүлэмж'),'interpretation':t('Reading & interpretation','Уншлага ба тайлбар')}[s['kind']]
            st.markdown(f'<article class="story"><div class="eyebrow">{kind} · {sfmt(s["sections"])}</div><h2>{esc(loc(s["title"]))}</h2>{text_html(loc(s["body"]))}</article>',unsafe_allow_html=True)
            evidence(s['sections'],c['id'])
    else:
        for point in loc(c['takeaways']):st.markdown('- '+point)
        st.info(loc(c['discussion']));evidence(c['sections'],c['id'])


def render_quiz(c):
    cid=c['id'];questions=c['quiz'];saved=progress['quiz'].get(str(cid));complete=bool(saved and saved.get('complete'))
    mode=control('radio',t('Practice mode','Дасгалын хэлбэр'),['full','mistakes'],f'quiz_mode_{cid}',
                 format_func=lambda x:t('Full chapter quiz','Бүлгийн бүтэн сорил') if x=='full' else t('Review my mistakes','Алдаагаа давтах'),horizontal=True)
    if saved:
        label=t('Latest full quiz','Сүүлийн бүтэн сорил') if complete else t('Imported partial quiz','Оруулсан дутуу сорил')
        st.info(f'{label}: {saved["score"]}/{len(questions)} · '+t(f'{len(saved["answers"])} answered',f'{len(saved["answers"])} асуултад хариулсан'))
    if mode=='mistakes':
        selected=missed_questions(questions,progress,cid)
        if not saved:
            st.info(t('Submit a chapter quiz first to create a mistake review.','Эхлээд бүлгийн сорил өгч алдааны дасгал үүсгэнэ үү.'));return
        if not selected:
            st.success(t('No mistakes in your submitted answers.','Илгээсэн хариултад алдаа алга.'));return
        st.caption(t('Practice corrections are tracked separately; they do not rewrite the full-quiz score.','Алдааны давталтыг тусад нь тэмдэглэнэ. Бүтэн сорилын дүнг өөрчлөхгүй.'))
        review_answers={}
        for q in selected:
            st.markdown('**'+loc(q['question'])+'**')
            previous=saved['answers'][q['id']]
            st.caption(t('Previous answer: ','Өмнөх хариулт: ')+loc(q['options'])[previous])
            review_answers[q['id']]=control('radio',t('Try again','Дахин оролдох'),list(range(len(q['options']['en']))),
                   'review_'+q['id'],index=None,format_func=lambda i,q=q:loc(q['options'])[i])
            if q['id'] in progress['reviewed']:
                st.success(t('Correctly practised. ','Зөв давтсан. ')+loc(q['explanation']));evidence(q['sections'],cid)
        if st.button(t('Check practice answers','Дасгалын хариулт шалгах'),key=f'check_review_{cid}',type='primary'):
            if any(v is None for v in review_answers.values()):
                st.warning(t('Answer every practice question first.','Эхлээд дасгалын бүх асуултад хариулна уу.'))
            else:
                mastered={q['id'] for q in selected if review_answers[q['id']]==q['correct']}
                # Replace practice marks for these questions so later errors stay visible.
                progress['reviewed']=sorted((set(progress['reviewed'])-{q['id'] for q in selected})|mastered)
                st.session_state[f'review_checked_{cid}']=True
                st.rerun()
        if st.session_state.get(f'review_checked_{cid}'):
            for q in selected:
                if q['id'] not in progress['reviewed']:
                    st.info(t('Review: ','Дахин харах: ')+loc(q['explanation']));evidence(q['sections'],cid)
        return
    seed_key=f'quiz_seed_{cid}'
    st.session_state.setdefault(seed_key,0)
    if not complete and st.button(t('Mix question and answer order','Асуулт, хариултын дарааллыг холих'),key=f'mix_{cid}'):
        st.session_state[seed_key]+=1;st.rerun()
    st.caption(t(f'{len(questions)} questions. Mixing keeps your chosen answers attached to their question IDs.',
                 f'{len(questions)} асуулт. Холиход сонгосон хариулт асуултын ID-тайгаа хэвээр үлдэнэ.'))
    answers={}
    for n,(q,option_order) in enumerate(ordered_quiz(questions,st.session_state[seed_key]),1):
        key='answer_'+q['id']
        if saved and q['id'] in saved['answers'] and (complete or key not in st.session_state):st.session_state[key]=saved['answers'][q['id']]
        answers[q['id']]=control('radio',f'{n}. {loc(q["question"])}',option_order,key,index=None,
                                format_func=lambda i,q=q:loc(q['options'])[i],disabled=complete)
        if complete:
            prefix=t('Correct. ','Зөв. ') if answers[q['id']]==q['correct'] else t('Review this one. ','Үүнийг дахин хараарай. ')
            st.info(prefix+loc(q['explanation']));evidence(q['sections'],cid)
    if not complete and st.button(t('Check my answers','Хариултаа шалгах'),key=f'check_quiz_{cid}',type='primary'):
        try:score_quiz(questions,answers)
        except ValueError:st.warning(t(f'Answer all {len(questions)} questions first.',f'Эхлээд {len(questions)} асуултад бүгдэд нь хариулна уу.'))
        else:progress['quiz'][str(cid)]=quiz_result(questions,answers);st.rerun()
    if saved and st.button(t('Start this quiz again','Энэ сорилыг дахин эхлэх'),key=f'retake_{cid}'):
        del progress['quiz'][str(cid)]
        for q in questions:
            st.session_state['answer_'+q['id']]=None
        progress['reviewed']=sorted(set(progress['reviewed'])-{q['id'] for q in questions})
        st.rerun()


def journey():
    cid=control('select',t('Guided chapter','Хөтөчтэй бүлэг'),list(CHAPTERS),'journey_chapter',format_func=chapter_label)
    st.session_state['last_read_chapter']=cid;st.session_state['reading_started']=True
    c=CHAPTERS[cid]
    heading(t('YOUR CHAPTER JOURNEY','ТАНЫ БҮЛГИЙН АЯЛАЛ'),loc(c['title']),t('Read, meet the people, explore places, then check and reflect.','Уншиж, хүмүүстэй танилцаж, газрыг судлаад мэдлэгээ шалгаж эргэцүүлээрэй.'))
    stages=[('Read','Унших'),('People','Хүмүүс'),('Places','Газар'),('Quiz','Сорил'),('Review','Эргэцүүлэл')]
    step=control('radio',t('Journey step','Аяллын алхам'),list(range(5)),f'journey_step_{cid}',
                 format_func=lambda i:f'{i+1}. '+t(*stages[i]),horizontal=True)
    st.caption(t('These are navigation steps, not automatic completion marks.','Эдгээр нь хөтлөх алхмууд болохоос автоматаар дуусгасан тэмдэглэгээ биш.'))
    if step==0:render_reading(c)
    elif step==1:
        cols=st.columns(3)
        for i,pid in enumerate(c['people']):
            with cols[i%3]:
                with st.container(border=True):
                    profile_picture(pid,compact=True)
                    st.markdown('**'+person_label(pid)+'**');st.write(loc(PEOPLE[pid]['role']))
                    if st.button(t('Open profile','Танилцуулга нээх'),key=f'journey_person_{cid}_{pid}'):
                        st.session_state['return_to_journey']=cid;go_to('people',pid=pid)
    elif step==2:
        places=[p for p in DATA['places'] if cid in p['chapters']]
        if not places:st.info(t('No place reference is linked to this chapter in the collection.','Энэ цуглуулгад бүлэгтэй холбосон газрын лавлах байхгүй.'))
        for p in places:
            small_card(loc(p['name']),loc(p['description']),t('Approximate modern reference','Өнөөгийн баримжаа лавлах'))
            evidence(p['sections'],cid)
        if st.button(t('Explore the place map','Газрын зургийг судлах')):
            st.session_state['places_chapter']=cid;st.session_state['return_to_journey']=cid;go_to('places')
    elif step==3:render_quiz(c)
    else:
        for point in loc(c['takeaways']):st.markdown('- '+point)
        st.info(loc(c['discussion']))
        done=cid in progress['completed'];saved=progress['quiz'].get(str(cid))
        st.write(t('Reading marked complete: ','Уншсан тэмдэглэгээ: ')+t('Yes','Тийм') if done else t('Reading not marked yet.','Уншсан гэж тэмдэглээгүй.'))
        if saved:st.write(t('Latest submitted answers: ','Сүүлийн илгээсэн хариулт: ')+f'{saved["score"]}/{len(c["quiz"])}')
        if st.button(t('Mark as unread' if done else 'Mark chapter as read','Уншаагүй болгох' if done else 'Уншсан гэж тэмдэглэх'),key=f'journey_mark_{cid}'):
            progress['completed']=sorted(set(progress['completed'])^{cid});st.rerun()
        if cid<12 and st.button(t('Begin the next guided chapter','Дараагийн хөтөчтэй бүлгийг эхлэх'),type='primary'):
            go_to('journey',cid+1)
    a,b=st.columns(2)
    if a.button(t('Previous step','Өмнөх алхам'),disabled=step==0,key=f'previous_step_{cid}',use_container_width=True):
        st.session_state[f'journey_step_{cid}']=step-1;st.rerun()
    if b.button(t('Next step','Дараагийн алхам'),disabled=step==4,key=f'next_step_{cid}',type='primary',use_container_width=True):
        st.session_state[f'journey_step_{cid}']=step+1;st.rerun()


def coverage_page():
    heading(t('CHAPTER LINKS IN THIS COLLECTION','ЦУГЛУУЛГЫН БҮЛГИЙН ХОЛБОО'),t('People across the chapters','Бүлгүүд дэх хүмүүс'),
            t('See where the app links each selected profile to a chapter. These are curated guide links, not full-text mention counts or a measure of importance.',
              'Апп сонгосон хүн бүрийг аль бүлэгтэй холбосныг харна. Энэ нь хөтчийн сонгосон холбоо болохоос эх дэх дурдагдсан тоо, ач холбогдлын хэмжүүр биш.'))
    query=st.text_input(t('Filter people','Хүмүүсийг шүүх'),key=f'coverage_search_{lang}')
    chosen=control('select',t('Limit to a chapter','Бүлгээр хязгаарлах'),[0,*CHAPTERS],'coverage_chapter',format_func=chapter_label)
    ids=[p['id'] for p in search_people(DATA['people'],query,chosen)]
    if not ids:st.info(t('No profiles match these filters.','Энэ шүүлтүүрт тохирох танилцуулга алга.'));return
    people,chapters,z=chapter_links(DATA,ids,None if chosen==0 else [chosen])
    hover=[[t('Linked in this guide','Энэ хөтөчид холбосон') if v else t('No link recorded here','Энд холбоо бүртгээгүй') for v in row] for row in z]
    fig=go.Figure(go.Heatmap(z=z,x=[c['id'] for c in chapters],y=[person_label(p['id']) for p in people],
           zmin=0,zmax=1,colorscale=[[0,'#F1F5F9'],[.49,'#F1F5F9'],[.5,'#1E3A5F'],[1,'#1E3A5F']],
           customdata=hover,hovertemplate='%{y}<br>'+t('Chapter ','Бүлэг ')+'%{x}<br>%{customdata}<extra></extra>',
           xgap=3,ygap=3,showscale=False))
    fig.update_layout(height=max(380,len(people)*26+100),paper_bgcolor='#FFFFFF',plot_bgcolor='#FFFFFF',
           font={'size':14,'color':INK},margin={'l':10,'r':20,'t':35,'b':45},
           xaxis={'title':t('Chapter','Бүлэг'),'dtick':1,'automargin':True},
           yaxis={'autorange':'reversed','automargin':True})
    st.plotly_chart(fig,use_container_width=True,theme=None,config={'displaylogo':False})
    st.caption(t('Navy = a profile–chapter link in this app. Pale = no link recorded in the collection; it does not prove absence from the original text.',
                 'Хар хөх = апп дахь хүн–бүлгийн холбоо. Цайвар = цуглуулгад холбоо бүртгээгүй; эхэд огт байхгүй гэсэн баталгаа биш.'))
    a,b=st.columns(2)
    pid=control('select',t('Open a linked profile','Холбоотой танилцуулга нээх'),ids,'coverage_person',format_func=person_label)
    if a.button(t('Open selected profile','Сонгосон танилцуулгыг нээх'),use_container_width=True):go_to('people',pid=pid)
    if b.button(t('Read selected chapter','Сонгосон бүлгийг унших'),disabled=chosen==0,use_container_width=True):go_to('read',chosen)
    rows=[{'person_id':p['id'],'person':localize(p['name'],'en'),'chapter':c['id'],'linked_in_app':z[i][j]}
           for i,p in enumerate(people) for j,c in enumerate(chapters)]
    st.download_button(t('Download chapter-link table · CSV','Бүлгийн холбооны хүснэгт татах · CSV'),
                       pd.DataFrame(rows).to_csv(index=False).encode('utf-8-sig'),'Nuuts_Tovchoo_Chapter_Links.csv','text/csv')
