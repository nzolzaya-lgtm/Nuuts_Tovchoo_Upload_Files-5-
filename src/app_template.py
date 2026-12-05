"""Нууц Товчооны Аялал · A source-linked bilingual reading companion.
All reading content and image bytes are embedded by scripts/build.py.
"""
import base64
import html
import json
import re
from datetime import datetime, timezone
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

# Internal helper documentation omitted from the running page.
import json
import math
import unicodedata

# Each entry maps a section number to a brief explanation and source references
# These are original educational summaries, not verbatim transcriptions











PEOPLE = {p['id']:p for p in DATA['people']}
CHAPTERS = {c['id']:c for c in DATA['chapters']}
GOLD='#1E3A5F'; INK='#172033'; MUTED='#475569'; PAPER='#172033'
PAGES={'home':('The journey','Аяллын эхлэл'),'read':('Read the chapters','Бүлгүүдийг унших'),
       'people':('Follow a person','Хүний мөрөөр'),'connections':('People & relationships','Хүмүүс ба холбоо'),
       'timeline':('Story timeline','Өгүүлэмжийн дараалал'),'places':('Explore the places','Газруудыг таних'),
       'words':('Words & meanings','Үг ба утга'),'quiz':('Chapter quiz','Бүлгийн сорил'),
       'journey':('Guided chapter journey','Хөтөчтэй бүлгийн аялал'),'coverage':('People by chapter','Бүлгүүд дэх хүмүүс'),'progress':('My learning','Миний суралцахуй'),'sources':('Sources & notes','Эх сурвалж, тайлбар')}
THEMES={'family':('Family','Гэр бүл'),'loyalty':('Loyalty','Үнэнч байдал'),'power':('Power','Эрх мэдэл'),
        'survival':('Survival','Амьд үлдэх'),'leadership':('Leadership','Манлайлал'),'war':('War','Дайн'),
        'belief':('Belief','Итгэл үнэмшил'),'law':('Law & order','Хууль, журам')}

st.set_page_config(page_title='Нууц Товчооны Аялал', page_icon='📖', layout='wide')
st.session_state.setdefault('language','English')
lang='mn' if st.session_state['language']=='Монгол' else 'en'

def t(en,mn): return mn if lang=='mn' else en
def loc(value): return localize(value,lang)
def esc(value): return html.escape(str(value),quote=True)
def sfmt(sections):
    a,b=sections
    return f'§ {a}' if a==b else f'§§ {a}–{b}'
def chapter_label(cid):
    return t('All chapters','Бүх бүлэг') if cid==0 else f'{cid:02d} · {loc(CHAPTERS[cid]["title"])}'
def person_label(pid): return loc(PEOPLE[pid]['name'])
def sync_control(widget,canonical): st.session_state[canonical]=st.session_state[widget]
def control(kind,label,options,key,index=0,format_func=str,**kwargs):
    default=options[index] if index is not None else None
    current=st.session_state.get(key,default)
    if current is not None and current not in options: current=default
    st.session_state[key]=current
    widget=f'{key}__{lang}'
    if st.session_state.get(widget)!=current: st.session_state[widget]=current
    render=st.selectbox if kind=='select' else st.radio
    value=render(label,options,index=None,
                 format_func=format_func,key=widget,on_change=sync_control,args=(widget,key),**kwargs)
    st.session_state[key]=value
    return value
def go_to(page,cid=None,pid=None):
    st.session_state['page']=page
    if page=='read':st.session_state['reader_mode']='story';st.session_state['reading_started']=True
    if cid is not None: st.session_state['chapter_id']=int(cid);st.session_state['quiz_chapter']=int(cid)
    if page=='journey':
        st.session_state['reading_started']=True
        if cid is not None:st.session_state['journey_chapter']=int(cid)
    if pid: st.session_state['person_id']=pid;st.session_state['reset_person_filters']=True;st.session_state['people_view']='profile'
    st.rerun()
def image_url(iid):
    return f'data:{DATA["images"][iid].get("mime_type","image/jpeg")};base64,{IMAGE_BYTES[iid]}'
def text_html(text):
    value=esc(text)
    names={n for p in DATA['people'] for n in [loc(p['name']),*loc(p['name']).split(' · '),*p.get('aliases',[])] if len(n)>3}
    pattern='|'.join(re.escape(esc(n)) for n in sorted(names,key=len,reverse=True))
    if pattern:value=re.sub(pattern,lambda m:f'<strong>{m.group(0)}</strong>',value)
    return ''.join(f'<p>{p}</p>' for p in value.split('\n\n'))
def picture(iid,cls='picture',caption=True):
    if iid not in IMAGE_BYTES:return
    item=DATA['images'][iid]
    st.image(base64.b64decode(IMAGE_BYTES[iid]),use_container_width=True)
    if caption:
        st.caption(f'{loc(item["caption"])} · {item.get("creator",item.get("credit",""))} · {item["license"]}')
def evidence(sections,cid=None):
    cid=cid or chapter_of(sections[0])
    url=f'{DATA["sources"][0]["url"]}#page={DATA["chapter_pdf_pages"][cid-1]}'
    st.markdown(f'<div class="evidence">{sfmt(sections)} · <a href="{url}" target="_blank" rel="noopener">{t("Read the chapter in the source","Эх сурвалжийн бүлгийг үзэх")}</a></div>',unsafe_allow_html=True)
def heading(kicker,title,subtitle=''):
    st.caption(kicker)
    st.title(title)
    if subtitle:st.write(subtitle)
def small_card(title,body,kicker=''):
    with st.container(border=True):
        if kicker:st.caption(kicker)
        st.subheader(title)
        st.write(body)

# LEARNING UI HELPERS

st.html('<style>\n:root{--book-bg:#F8FAFC;--book-panel:#FFFFFF;--book-ink:#172033;--book-muted:#475569;--book-blue:#1E3A5F;--book-border:#D7E0E9;}\nhtml,body,.stApp{font-family:Arial,"DejaVu Sans",sans-serif;color:var(--book-ink);}\n.stApp,[data-testid="stAppViewContainer"]{background:var(--book-bg);}\n[data-testid="stHeader"]{background:rgba(248,250,252,.96);}\n.block-container{padding:4rem 2.4rem 2rem;max-width:1260px;}\n[data-testid="stSidebar"]{background:#FFFFFF;border-right:1px solid var(--book-border);}\n[data-testid="stSidebar"] .block-container{padding:1.6rem 1.1rem;}\n.stApp h1,.stApp h2,.stApp h3,.stApp h4{font-family:Arial,"DejaVu Sans",sans-serif;color:var(--book-ink);letter-spacing:-.025em;}\n.stApp h1{font-size:2.15rem;font-weight:750;line-height:1.25;padding-top:.2rem;}\n.stApp h2{font-size:1.65rem;font-weight:700;line-height:1.35;}\n.stApp h3{font-size:1.22rem;font-weight:700;line-height:1.45;}\n.stApp p,.stApp li{font-size:1.05rem;line-height:1.8;color:var(--book-ink);}\n[data-testid="stCaptionContainer"]{opacity:1;}\n[data-testid="stCaptionContainer"] p{font-size:.88rem;line-height:1.65;color:var(--book-muted);}\n[data-testid="stSidebar"] p,[data-testid="stSidebar"] label{font-size:.94rem;}\n[data-testid="stSidebar"] [role="radiogroup"] label{padding:.4rem .5rem;border-radius:.5rem;}\n[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked){background:#DBEAFE;}\n[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) p{color:#17385D;font-weight:700;}\n[data-testid="stTextInput"] input,[data-testid="stNumberInput"] input{background:#FFFFFF;color:#172033;border:1px solid var(--book-border);border-radius:.5rem;}\n[data-baseweb="select"]>div{background:#FFFFFF;color:#172033;border-color:var(--book-border);}\n[data-baseweb="popover"] li{background:#FFFFFF;color:#172033;}\n[data-testid="stWidgetLabel"] p{font-size:.97rem;color:#334155;font-weight:600;}\n.stButton button,.stDownloadButton button{border-radius:.6rem;min-height:2.8rem;font-size:1rem;font-weight:650;border:1px solid #B9C8D8;background:#FFFFFF;color:#1E3A5F;}\n.stButton button p,.stDownloadButton button p{color:inherit;font-size:1rem;line-height:1.45;background:transparent;}\n.stButton button[kind="primary"],[data-testid="stBaseButton-primary"]{background:#1E3A5F;color:#FFFFFF;border-color:#1E3A5F;}\n.stButton button[kind="primary"] p,[data-testid="stBaseButton-primary"] p{color:#FFFFFF!important;background:transparent!important;}\n.stButton button:hover,.stDownloadButton button:hover{border-color:#1E3A5F;background:#EFF6FF;color:#1E3A5F;}\n.stButton button[kind="primary"]:hover{background:#294F7D;color:#FFFFFF;}\n.stButton button:focus-visible,.stDownloadButton button:focus-visible{outline:3px solid #93C5FD;outline-offset:2px;}\n[data-testid="stVerticalBlockBorderWrapper"]>div{border-color:var(--book-border);border-radius:.8rem;}\n[data-testid="stMetric"]{background:#FFFFFF;border:1px solid var(--book-border);border-radius:.8rem;padding:.7rem 1rem;}\n[data-testid="stMetricLabel"] p{color:#475569;font-size:.95rem;}\n[data-testid="stMetricValue"] p{font-size:2rem;font-weight:750;line-height:1.3;color:#1E3A5F;}\n[data-testid="stMetricValue"]{color:#1E3A5F;font-weight:750;font-size:2rem;}\n[data-testid="stImage"] img{border-radius:.8rem;}\n.eyebrow{color:#5B6779;font-size:.85rem;font-weight:700;letter-spacing:.08em;margin-bottom:.4rem;}\n.intro{font-size:1.05rem;color:#475569;line-height:1.85;max-width:830px;}\n.panel,.chapter-card{background:#FFFFFF;color:#172033;border:1px solid var(--book-border);border-radius:.8rem;padding:1.3rem;margin:.4rem 0 1rem;}\n.story{background:#FFFFFF;color:#172033;border:1px solid var(--book-border);border-left:4px solid #6F91B8;border-radius:.8rem;padding:1.8rem 2rem;margin:1rem 0;}\n.story p{color:#243347;font-size:1.15rem;line-height:1.95;}\n.story h2{font-family:Arial,sans-serif;color:#172033;font-size:1.5rem;margin:.3rem 0 1rem;}\n.story strong{color:#172033;font-weight:750;}\n.evidence{font-size:.9rem;color:#475569;padding:.4rem 0 .9rem;line-height:1.65;}\n.evidence a,.stApp a{color:#174B87;text-underline-offset:3px;}\n.tag{display:inline-block;padding:.3rem .65rem;background:#EEF4FA;border:1px solid #CEDBEA;color:#244665;border-radius:2rem;margin:0 .35rem .5rem 0;font-size:.88rem;}\n.person-name{font-family:Arial,sans-serif;font-size:2rem;font-weight:750;color:#172033;line-height:1.3;margin:.5rem 0 1rem;}\n.monogram{height:180px;background:#EAF0F6;border:1px solid #C9D6E5;border-radius:.8rem;display:flex;align-items:center;justify-content:center;color:#1E3A5F;font-family:Arial,sans-serif;font-size:3rem;font-weight:700;}\n.footer{color:#5B6779;font-size:.9rem;line-height:1.7;padding:1.2rem 0;border-top:1px solid var(--book-border);margin-top:2rem;}\n[data-testid="stAlert"] p{color:#172033;}\n@media(max-width:800px){.block-container{padding:4rem 1rem 2rem;}.stApp h1{font-size:1.8rem;}.stApp h2{font-size:1.45rem;}.story{padding:1.2rem 1.1rem;}.story p{font-size:1.08rem;}.person-name{font-size:1.8rem;}}\n.st-key-portrait_gallery [data-testid="stImage"] img{width:100%;aspect-ratio:3/4;object-fit:contain;background:#EEF2F6;}\n.st-key-portrait_gallery h3{font-size:1.12rem;line-height:1.4;min-height:3.1rem;}\n\n.book-kicker{display:flex;align-items:center;gap:.7rem;color:#475569;font-size:.88rem;font-weight:650;letter-spacing:.045em;line-height:1.5;}\n.book-kicker:after{content:"";display:inline-block;width:64px;height:2px;background:#AC8654;}\n[data-testid="stSidebar"] [role="radiogroup"] label{padding:.32rem .5rem;}\ninput[type="radio"],input[type="checkbox"]{accent-color:#1E3A5F;}\n[data-testid="stRadioOption"]:has(input:checked)>div>div:first-child{background-color:#1E3A5F!important;border-color:#1E3A5F!important;}\n[data-testid="stRadio"] label[data-baseweb="radio"]:has(input:checked)>div:first-child{background-color:#1E3A5F!important;}\n[data-testid="stProgressBarTrack"]{background-color:#E5EBF2!important;}\n[data-testid="stProgressBarTrack"]>div{background-color:#1E3A5F!important;}\n[data-testid="stProgress"] [data-baseweb="progress-bar"]>div>div{background-color:#E5EBF2!important;}\n[data-testid="stProgress"] [data-baseweb="progress-bar"]>div>div>div{background-color:#1E3A5F!important;}\n</style>')

st.session_state.setdefault('page','home')
st.session_state.setdefault('chapter_id',1)
st.session_state.setdefault('quiz_chapter',1)
st.session_state.setdefault('person_id','chinggis')
st.session_state.setdefault('learning',empty_progress())
sync_browser_save()
if st.session_state.pop('reset_person_filters',False):
    st.session_state['people_chapter']=0
    for reset_key in ['person_search_en','person_search_mn']:
        st.session_state.pop(reset_key,None)
progress=st.session_state['learning']

NAV_GROUPS={'read':['home','journey','read'],'people':['people','connections'],'explore':['timeline','places','words','coverage'],'quiz':['quiz'],'progress':['progress']}
NAV_LABELS={'read':('Read','Унших'),'people':('People','Хүмүүс'),'explore':('Explore','Судлах'),'quiz':('Quiz','Сорил'),'progress':('My learning','Миний суралцахуй')}
NAV_PAGES={'journey':('Guided chapter journey','Хөтөчтэй бүлгийн аялал'),'coverage':('People by chapter','Бүлгүүд дэх хүмүүс'),'home':('Overview','Нүүр хуудас'),'read':('Chapters','Бүлгүүд'),'people':('Profiles & pictures','Танилцуулга, зураг'),'connections':('Relationships','Холбоо харилцаа'),'timeline':('Story timeline','Өгүүлэмжийн дараалал'),'places':('Places','Газар нутаг'),'words':('Words & meanings','Үг ба утга')}

def change_nav_group(widget):
    group=st.session_state.get(widget)
    if group in NAV_GROUPS:st.session_state['page']=NAV_GROUPS[group][0]

with st.sidebar:
    st.markdown('### Нууц Товчооны Аялал')
    st.caption('The Secret History Journey')
    st.selectbox('Language / Хэл',['English','Монгол'],key='language')
    with st.expander(t('Reading controls','Унших тохиргоо')):
        control('select',t('Story text size','Түүхийн үсгийн хэмжээ'),[18,20,22],'reader_size',format_func=lambda v:f'{v} px')
        control('select',t('Line spacing','Мөр хоорондын зай'),[1.7,1.95,2.2],'reader_spacing',index=1,
                format_func=lambda v:t('Standard','Энгийн') if v==1.7 else t('Comfortable','Тухтай') if v==1.95 else t('Spacious','Өргөн'))
        control('select',t('Reading width','Унших хэсгийн өргөн'),['comfortable','wide'],'reader_width',
                format_func=lambda v:t('Comfortable column','Тухтай багана') if v=='comfortable' else t('Wide','Өргөн'))
        control('radio',t('Reading layout','Унших байрлал'),['regular','focus'],'reader_focus',
                format_func=lambda v:t('Regular','Энгийн') if v=='regular' else t('Focus · hide sidebar','Төвлөрөх · хажуу цэсгүй'))

    current=st.session_state.get('page','home')
    group=next((g for g,items in NAV_GROUPS.items() if current in items),None)
    nav_key=f'nav_group__{lang}'
    if st.session_state.get(nav_key)!=group:st.session_state[nav_key]=group
    st.radio(t('SECTIONS','ХЭСГҮҮД'),list(NAV_GROUPS),index=None,
             format_func=lambda g:t(*NAV_LABELS[g]),key=nav_key,on_change=change_nav_group,args=(nav_key,))
    if group and len(NAV_GROUPS[group])>1:
        page=control('select',t('Open','Нээх'),NAV_GROUPS[group],'page',format_func=lambda p:t(*NAV_PAGES[p]))
    else:page=current
    st.divider()
    st.caption(t('Your reading journey','Таны уншлагын аялал'))
    st.progress(len(progress['completed'])/12,text=t(f'{len(progress["completed"])}/12 chapters read',f'{len(progress["completed"])}/12 бүлэг уншсан'))
    if st.button(t('Sources & notes','Эх сурвалж, тайлбар'),key='nav_sources',type='primary' if page=='sources' else 'secondary',use_container_width=True):go_to('sources')
    st.caption(t('English & Mongolian · No account needed','Монгол, Англи · Бүртгэл шаардахгүй'))


size=st.session_state.get('reader_size',18)
spacing=st.session_state.get('reader_spacing',1.95)
width='760px' if st.session_state.get('reader_width','comfortable')=='comfortable' else '100%'
st.html(f'<style>.story{{max-width:{width};margin-left:auto;margin-right:auto}}.story p{{font-size:{size}px!important;line-height:{spacing}!important}}.story h2{{overflow-wrap:anywhere}}.st-key-guided_steps label{{min-height:44px}}</style>')
if st.session_state.get('reader_focus')=='focus':
    st.html('<style>[data-testid="stSidebar"]{display:none}</style>')
    def leave_focus():st.session_state['reader_focus']='regular'
    st.button(t('Exit reading focus','Төвлөрөх горимоос гарах'),on_click=leave_focus,key='exit_reading_focus')
if st.session_state.get('_browser_invalid'):
    st.warning(t('The saved browser copy could not be read. This session is still available; use a valid progress export if needed.',
                 'Хөтөч дээрх хадгалсан хуулбарыг уншиж чадсангүй. Энэ сесс хэвээр; шаардлагатай бол зөв бүтэцтэй ахицын файл ашиглаарай.'))
# Page headings are rendered natively below; no duplicated masthead.

def chapter_cards(chapters,key='gallery'):
    for start in range(0,len(chapters),3):
        cols=st.columns(3,gap='medium')
        for col,c in zip(cols,chapters[start:start+3]):
            with col:
                with st.container(border=True):
                    label=t('Read','Уншсан') if c['id'] in progress['completed'] else sfmt(c['sections'])
                    st.caption(f'{t("Chapter","Бүлэг")} {c["id"]:02d} · {label}')
                    st.subheader(loc(c['title']))
                    st.write(loc(c['subtitle']))
                    if st.button(t('Open chapter','Бүлгийг нээх'),key=f'{key}_{c["id"]}',use_container_width=True):go_to('read',c['id'])

def show_prediction(c):
    q=c['prediction']
    st.subheader(t('Pause the story. What happens next?','Түр азнаарай. Дараа нь юу болох вэ?'))
    st.caption(t('Choose what the book narrates next. This is a reading activity, not an alternate history.','Номд цааш юу өгүүлдгийг сонгоорой. Энэ нь өөр түүх зохиох бус, уншлагын дасгал юм.'))
    choice=control('radio',loc(q['question']),list(range(len(q['options']['en']))),f'predict_{c["id"]}',index=None,format_func=lambda i:loc(q['options'])[i])
    if st.button(t('Reveal the next event','Дараагийн үйл явдлыг харах'),key=f'reveal_{c["id"]}'):
        if choice is None: st.warning(t('Choose an answer first.','Эхлээд хариултаа сонгоно уу.'))
        else: st.session_state[f'revealed_{c["id"]}']=True
    if st.session_state.get(f'revealed_{c["id"]}'):
        if choice==q['correct']: st.success(t('You followed the story well.','Та өгүүлэмжийг сайн дагажээ.'))
        st.info(loc(q['explanation']));evidence(q['sections'],c['id'])


def home():
    intro_col,image_col=st.columns([1.3,1],gap='large')
    with intro_col:
        st.markdown(f'<div class="book-kicker">{esc(t("Read · Explore · Remember","Унш · Судал · Тогтоо"))}</div>',unsafe_allow_html=True)
        st.title('Нууц Товчооны Аялал')
        st.write(t('Read the Secret History of the Mongols through chapter stories, people, places, and short quizzes. Choose a chapter and begin your journey.','Монголын нууц товчоог бүлгийн түүх, хүмүүс, газар нутаг, богино сорилоор судлаарай. Бүлгээ сонгоод уншлагын аяллаа эхлүүлээрэй.'))
        unread=next((c['id'] for c in DATA['chapters'] if c['id'] not in progress['completed']),1)
        last=st.session_state.get('last_read_chapter',unread)
        target=unread if last in progress['completed'] else last
        started=bool(st.session_state.get('reading_started') or progress['completed'] or progress['quiz'])
        label=t(f'Continue chapter {target}',f'{target}-р бүлгийг үргэлжлүүлэх') if started else t('Start chapter 1','1-р бүлгийг эхлэх')
        if len(progress['completed'])==12:label=t('Read a chapter again','Бүлгийг дахин унших')
        if st.button(label,type='primary',key='home_reading_action',use_container_width=True):go_to('journey',target)
        st.caption(t('A guided path: Read · People · Places · Quiz · Review','Хөтөчтэй зам: Унших · Хүмүүс · Газар · Сорил · Эргэцүүлэл'))
    with image_col:
        st.image(base64.b64decode(IMAGE_BYTES['hero']),use_container_width=True)
        hero=DATA['images']['hero']
        st.caption(f'[{t("Onon River, Khentii","Онон гол, Хэнтий")}]({hero["source_url"]}) · {hero["creator"]} · [{hero["license"]}]({hero["license_url"]})')
    c1,c2,c3,c4=st.columns(4)
    c1.metric(t('Chapter guides','Бүлгийн тайлбар'),len(DATA['chapters']))
    c2.metric(t('People to meet','Танилцах хүн'),len(DATA['people']))
    c3.metric(t('Your progress','Таны ахиц'),f'{len(progress["completed"])}/12')
    c4.metric(t('Quiz questions','Сорилын асуулт'),sum(len(c['quiz']) for c in DATA['chapters']))
    a,b,c=st.columns(3)
    if a.button(t('Meet the people','Хүмүүстэй танилцах'),use_container_width=True):go_to('people')
    if b.button(t('See all 26 pictures','26 зургийг бүгдийг үзэх'),use_container_width=True):st.session_state['people_view']='gallery';go_to('people')
    if c.button(t('Try a quiz','Сорил турших'),use_container_width=True):go_to('quiz',1)
    st.header(t('Choose your chapter','Бүлгээ сонгоорой'))
    a,b=st.columns([2,1])
    query=a.text_input(t('Search chapters','Бүлэг хайх'),placeholder=t('A person, a place, or a theme','Хүний нэр, газар, сэдэв'),key=f'chapter_search_{lang}')
    theme=b.selectbox(t('Theme','Сэдэв'),['all',*THEMES],format_func=lambda k:t('All themes','Бүх сэдэв') if k=='all' else THEMES[k][0 if lang=='en' else 1],key=f'theme_{lang}')
    found=[c for c in DATA['chapters'] if (theme=='all' or theme in c['themes']) and (not query or fold(query) in fold(json.dumps([c['title'],c['summary'],c['subtitle'],[PEOPLE[p]['name'] for p in c['people']]],ensure_ascii=False)))]
    if not found:st.info(t('No chapters match. Try a name such as Temujin or Jamukha.','Тохирох бүлэг олдсонгүй. Тэмүжин, Жамуха зэрэг нэрээр хайж үзээрэй.'))
    chapter_cards(found)
    with st.expander(t('What am I reading?','Би юу уншиж байна вэ?')):
        st.write(loc(DATA['about']['edition_note']));st.write(loc(DATA['about']['uncertainty']))

def read_chapter():
    cid=control('select',t('Choose a chapter','Бүлэг сонгох'),list(CHAPTERS),'chapter_id',format_func=chapter_label)
    st.session_state['reading_started']=True;st.session_state['last_read_chapter']=cid
    c=CHAPTERS[cid]
    heading(t(f'CHAPTER {cid:02d} · {sfmt(c["sections"])}',f'{cid:02d}-Р БҮЛЭГ · {sfmt(c["sections"])}'),loc(c['title']),loc(c['subtitle']))
    if st.button(t('Open the guided journey for this chapter','Энэ бүлгийн хөтөчтэй аяллыг нээх')):go_to('journey',cid)
    render_reading(c)
    st.subheader(t('People in this chapter','Энэ бүлгийн хүмүүс'))
    cols=st.columns(min(4,len(c['people'])))
    for i,pid in enumerate(c['people']):
        if cols[i%len(cols)].button(person_label(pid),key=f'read_person_{cid}_{pid}',use_container_width=True):go_to('people',cid,pid)
    with st.expander(t('Words to know','Мэдэх үгс')):
        for g in DATA['glossary']:
            if cid in g['chapters']:st.markdown(f'**{loc(g["term"])}** — {loc(g["definition"])}')
    show_prediction(c)
    st.info(loc(c['discussion']))
    a,b=st.columns(2);done=cid in progress['completed']
    if a.button(t('Mark as unread' if done else 'Mark chapter as read','Уншаагүй болгох' if done else 'Уншсан гэж тэмдэглэх'),key=f'mark_{cid}',use_container_width=True):
        progress['completed']=sorted(set(progress['completed'])^{cid});st.rerun()
    if b.button(t('Take this chapter’s quiz','Энэ бүлгийн сорил өгөх'),type='primary',use_container_width=True):go_to('quiz',cid)
    a,b=st.columns(2)
    if cid>1 and a.button(t('Previous chapter','Өмнөх бүлэг'),use_container_width=True):go_to('read',cid-1)
    if cid<12 and b.button(t('Next chapter','Дараагийн бүлэг'),use_container_width=True):go_to('read',cid+1)


def picture_type(item):
    labels={'historical_depiction':('Historical depiction','Түүхэн дүрслэл'),
            'statue_photo':('Photograph of a modern statue','Орчин үеийн хөшөөний гэрэл зураг'),
            'ai_illustration':('AI illustration · imagined likeness','ХО-оор бүтээсэн зураг · төсөөллийн төрх'),
            'symbolic_illustration':('AI illustration · symbolic animal','ХО-оор бүтээсэн зураг · бэлгэдлийн амьтан')}
    return t(*labels.get(item.get('depiction_type'),('Picture','Зураг')))

def profile_picture(pid,compact=False):
    item=DATA['images'][PEOPLE[pid]['image_id']]
    st.image(base64.b64decode(IMAGE_BYTES[PEOPLE[pid]['image_id']]),use_container_width=True)
    st.caption(picture_type(item))
    st.caption(f'{item.get("creator",item.get("credit",""))} · {item["license"]}')
    if item.get('source_url'):
        st.markdown(f'[{t("Image source","Зургийн эх сурвалж")}]({item["source_url"]})')
    if not compact:st.caption(loc(item['description']))

def portrait_gallery(found):
    st.caption(t(f'{len(found)} profiles pictured · open a card to read their story.',f'{len(found)} дүрийн зураг · түүхийг нь уншихын тулд нээгээрэй.'))
    with st.container(key='portrait_gallery'):
        for start in range(0,len(found),4):
            cols=st.columns(4,gap='medium')
            for col,p in zip(cols,found[start:start+4]):
                with col:
                    with st.container(border=True):
                        st.subheader(loc(p['name']))
                        profile_picture(p['id'],compact=True)
                        st.write(loc(p['role']))
                        if st.button(t('Read profile','Танилцуулгыг унших'),key=f'portrait_{p["id"]}',use_container_width=True):go_to('people',pid=p['id'])

def people_page():
    if st.session_state.get('return_to_connections'):
        if st.button(t('Back to relationships','Холбоо харилцаа руу буцах')):
            st.session_state['return_to_connections']=False;go_to('connections')
    if st.session_state.get('return_to_journey'):
        if st.button(t('Back to my guided chapter','Хөтөчтэй бүлэгтээ буцах')):go_to('journey',st.session_state['return_to_journey'])
    heading(t('THE PEOPLE','ТҮҮХЭН ХҮМҮҮС'),t('Follow a person through the story','Нэг хүний мөрөөр түүхийг дагах'),t('Read their profile, then explore the chapters and relationships in which they appear.','Тухайн хүний тухай уншаад гардаг бүлэг, холбоо харилцааг нь судлаарай.'))
    view=control('radio',t('People view','Дүрүүдийг харах'),['profile','gallery'],'people_view',format_func=lambda k:t('One profile','Нэг дүрийн тухай') if k=='profile' else t('All pictures','Бүх зураг'),horizontal=True)
    a,b=st.columns([2,1]);query=a.text_input(t('Search names and roles','Нэр, үүргээр хайх'),key=f'person_search_{lang}')
    chapter=control('select',t('In a chapter','Бүлгээр харах'),[0,*CHAPTERS],'people_chapter',format_func=chapter_label)
    found=search_people(DATA['people'],query,chapter)
    if not found:st.info(t('No people match your search.','Таны хайлтад тохирох хүн олдсонгүй.'));return
    if view=='gallery':portrait_gallery(found);return
    pid=control('select',t('Choose a person','Хүн сонгох'),[p['id'] for p in found],'person_id',format_func=person_label)
    p=PEOPLE[pid]
    a,b=st.columns([1,2.2],gap='large')
    with a:
        profile_picture(pid)
        st.caption(t('Legendary figure in the text','Эхэд өгүүлсэн домгийн дүр') if p['kind']=='legendary' else loc(p['role']))
    with b:
        st.markdown(f'<div class="eyebrow">{esc(loc(p["role"]))}</div><div class="person-name">{esc(loc(p["name"]))}</div><article class="story">{text_html(loc(p["bio"]))}</article>',unsafe_allow_html=True)
        if loc(p['note']):st.info(loc(p['note']))
        evidence(p['sections'])
    st.subheader(t('Selected chapters in their story','Тухайн хүнтэй холбоотой сонгосон бүлгүүд'))
    for cid in p['chapters']:
        c=CHAPTERS[cid]
        with st.container(border=True):
            st.markdown(f'**{chapter_label(cid)}** · {sfmt(c["sections"])}')
            st.write(loc(c['subtitle']))
            if st.button(t('Read this chapter','Энэ бүлгийг унших'),key=f'path_{pid}_{cid}'):go_to('read',cid,pid)
    st.subheader(t('Connections in the narrative','Өгүүлэмж дэх холбоо'))
    edges=chapter_relationships(DATA,person=pid)
    if edges:
        for e in edges:
            other=e['target'] if e['source']==pid else e['source']
            st.markdown(f'**{person_label(e["source"])}** · {loc(e["label"])} · **{person_label(e["target"])}** — {sfmt(e["sections"])}')
            if st.button(t(f'Open {person_label(other)}',f'{person_label(other)}: танилцах'),key=f'other_{pid}_{e["source"]}_{e["target"]}_{e["type"]}_{e["chapters"][0]}'):go_to('people',pid=other)
    if st.button(t('Explore the relationship graph','Холбооны графикийг судлах'),type='primary'):st.session_state['graph_focus']=pid;go_to('connections')

EDGE_COLORS={'parent':'#2563EB','spouse':'#7C3AED','anda':'#B45309','ally':'#047857','rival':'#B91C1C'}
def network_figure(edges,focus=None,family=False):
    ids=set(v for e in edges for v in [e['source'],e['target']]);positions=graph_positions(ids,edges,family)
    fig=go.Figure();seen=set()
    for e in edges:
        x1,y1=positions[e['source']];x2,y2=positions[e['target']]
        names={'parent':t('Parent to child','Эцэг/эхээс хүүхэд'),'spouse':t('Spouse','Гэрлэлт'),'anda':t('Anda','Анд'),'ally':t('Alliance','Холбоотон'),'rival':t('Rivalry','Өрсөлдөгч')}
        fig.add_trace(go.Scatter(x=[x1,x2],y=[y1,y2],mode='lines',line={'width':2,'color':EDGE_COLORS[e['type']],'dash':'dash' if e['type']=='rival' else 'solid'},name=names[e['type']],showlegend=e['type'] not in seen,hoverinfo='skip'))
        seen.add(e['type'])
    ordered=sorted(ids)
    fig.add_trace(go.Scatter(x=[positions[i][0] for i in ordered],y=[positions[i][1] for i in ordered],mode='markers+text',text=[person_label(i).replace(' ','<br>',1) for i in ordered],textposition='top center',textfont={'size':14,'color':PAPER},marker={'size':[28 if i==focus else 18 for i in ordered],'color':[GOLD if i==focus else '#64748B' for i in ordered],'line':{'color':'#FFFFFF','width':2}},customdata=ordered,hovertemplate='%{text}<extra></extra>',showlegend=False))
    fig.update_layout(height=590,paper_bgcolor='#FFFFFF',plot_bgcolor='#FFFFFF',margin={'l':55,'r':55,'t':55,'b':40},font={'color':PAPER},legend={'orientation':'h','y':-.06,'font':{'size':14}},xaxis={'visible':False,'fixedrange':True},yaxis={'visible':False,'fixedrange':True},hoverlabel={'font_size':14,'bgcolor':'#FFFFFF','font_color':'#172033','bordercolor':'#CBD5E1'})
    # Leave room around the outermost labels, including two-line Mongolian names.
    xs=[p[0] for p in positions.values()];ys=[p[1] for p in positions.values()]
    padx=max(max(xs)-min(xs),1)*.2;pady=max(max(ys)-min(ys),1)*.22
    fig.update_xaxes(range=[min(xs)-padx,max(xs)+padx])
    fig.update_yaxes(range=[min(ys)-pady,max(ys)+pady])
    return fig

def connections():
    heading(t('FAMILY, FRIENDS & RIVALS','ГЭР БҮЛ, АНД, ӨРСӨЛДӨГЧ'),t('Relationships change with the story','Өгүүлэмжтэй хамт өөрчлөгдөх холбоо'),t('Filter by chapter to avoid treating a changing alliance as a permanent friendship.','Өөрчлөгддөг холбоог мөнхийн нөхөрлөл гэж үзэхгүйн тулд бүлгээр шүүж хараарай.'))
    a,b,c=st.columns([1,1.5,1])
    with a:cid=control('select',t('Chapter','Бүлэг'),[0,*CHAPTERS],'graph_chapter',format_func=chapter_label)
    with b:focus=control('select',t('Focus on','Төвд нь харах'),['all',*PEOPLE],'graph_focus',index=1,format_func=lambda p:t('Everyone connected','Холбоотой бүх хүн') if p=='all' else person_label(p))
    with c:mode=control('select',t('View','Харах'),['all','family'],'graph_mode',format_func=lambda x:t('All connections','Бүх холбоо') if x=='all' else t('Family only','Зөвхөн гэр бүл'))
    edges=chapter_relationships(DATA,cid,None if focus=='all' else focus,['parent','spouse'] if mode=='family' else None)
    if not edges:st.info(t('No recorded connections match these filters. Try another chapter or Everyone connected.','Энэ шүүлтүүрт тохирох холбоо бүртгэгдээгүй. Өөр бүлэг эсвэл бүх хүнийг сонгоорой.'));return
    graph_key=f'relationship_graph_{cid}_{focus}_{mode}'
    valid_ids=tuple({v for e in edges for v in (e['source'],e['target'])})
    fig=network_figure(edges,None if focus=='all' else focus,mode=='family')
    fig.update_layout(clickmode='event+select')
    st.plotly_chart(fig,use_container_width=True,theme=None,key=graph_key,on_select=lambda:open_graph_person(graph_key,valid_ids),
                    selection_mode='points',config={'displayModeBar':False})
    st.caption(t('Select a person’s point to open their profile. The focus selector and table remain available for keyboard navigation.',
                 'Хүний цэгийг сонгож танилцуулгыг нээнэ. Гар ашиглан сонгоход төвийн сонголт, хүснэгтийг ашиглаж болно.'))
    st.caption(t('Lines represent selected relationships described by the text. Parent lines run from the parent named first to the child named second in the evidence table. They do not show a complete genealogy.','Шугам нь эхэд өгүүлсэн сонгосон холбоог харуулна. Эцэг/эхийн холбоонд хүснэгтийн эхний хүн нь дараагийн хүний эцэг/эх болно. Энэ нь бүрэн угийн бичиг биш.'))
    rows=[{t('From','Эхний хүн'):person_label(e['source']),t('Relationship','Холбоо'):loc(e['label']),t('To','Хоёр дахь хүн'):person_label(e['target']),t('Sections','Зүйл'):sfmt(e['sections']),t('Chapters','Бүлэг'):', '.join(map(str,e['chapters']))} for e in edges]
    st.dataframe(pd.DataFrame(rows),hide_index=True,use_container_width=True)
    with st.expander(t('Read the relationship notes','Холбооны тайлбарыг унших')):
        for e in edges:st.markdown(f'**{person_label(e["source"])} · {person_label(e["target"])}** — {loc(e["note"])} ({sfmt(e["sections"])})')

def timeline():
    heading(t('A PATH THROUGH THE TEXT','ЭХИЙН ДАРААЛЛААР'),t('The story, one turning point at a time','Эргэлт бүрээр өгүүлэмжийг дагах'),t('This timeline follows numbered sections, not invented calendar dates. The text moves between legend, memory, events, and retrospective notices.','Энэ дараалал нь зохиомол он сар бус, зүйлийн дугаарыг дагана. Эхэд домог, дурсамж, үйл явдал, өнгөрснийг эргэн өгүүлэх мэдээ ээлжилдэг.'))
    cid=control('select',t('Choose a chapter range','Бүлгээр харах'),[0,*CHAPTERS],'timeline_chapter',format_func=chapter_label)
    scenes=[(c,s) for c in DATA['chapters'] if not cid or c['id']==cid for s in c['story']]
    fig=go.Figure(go.Scatter(x=[s['sections'][0] for c,s in scenes],y=[c['id'] for c,s in scenes],mode='lines+markers',line={'color':'#94A3B8','width':2},marker={'size':12,'color':[GOLD if s['kind']=='legend' else '#0F766E' for c,s in scenes]},text=[loc(s['title']) for c,s in scenes],customdata=[sfmt(s['sections']) for c,s in scenes],hovertemplate='%{text}<br>%{customdata}<extra></extra>'))
    fig.update_layout(height=420,paper_bgcolor='#FFFFFF',plot_bgcolor='#FFFFFF',font={'color':PAPER,'size':14},xaxis={'title':t('Numbered section in the book','Номын зүйлийн дугаар'),'range':[0,283],'gridcolor':'#E2E8F0'},yaxis={'title':t('Chapter','Бүлэг'),'dtick':1,'autorange':'reversed','gridcolor':'#E2E8F0'},margin={'l':45,'r':20,'t':20,'b':45})
    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
    st.caption(t('Navy marks a scene labelled as legend; teal marks other story panels. Spacing follows section numbers, not elapsed years.','Хар хөх цэг нь домог гэж тэмдэглэсэн хэсэг, ногоон нь бусад өгүүлэмжийн хэсэг. Хоорондын зай нь өнгөрсөн жил бус, зүйлийн дугаар юм.'))
    for c,s in scenes:
        with st.container(border=True):
            st.markdown(f'**{sfmt(s["sections"])} · {loc(s["title"])}**')
            st.write(loc(s['body']).split('\n\n')[0])
            if st.button(t('Read this turning point in its chapter','Энэ эргэлтийг бүлгээс нь унших'),key=f'timeline_{s["id"]}'):go_to('read',c['id'])
    st.info(t('Date notes: early-life dates and the colophon’s Rat Year are debated. The reference edition’s chronology for Ögedei’s accession differs from common modern dating. Read the source notes in chapter 12 rather than assigning a single exact date to every scene.','Огнооны тайлбар: бага насны он цаг, төгсгөлийн хулгана жилийн тухай санал зөрдөг. Сонгосон хөрвүүлгийн Өгэдэйн өргөмжлөлийн он нь өнөөгийн түгээмэл он тооллоос зөрдөг. Хэсэг бүрт яг он оноохын оронд 12-р бүлгийн тайлбарыг уншаарай.'))

def places_page():
    if st.session_state.get('return_to_journey'):
        if st.button(t('Back to my guided chapter','Хөтөчтэй бүлэгтээ буцах'),key='places_back_journey'):
            go_to('journey',st.session_state['return_to_journey'])
    heading(t('THE LANDSCAPE OF THE STORY','ӨГҮҮЛЭМЖИЙН ГАЗАР НУТАГ'),t('Rivers, mountains, and meeting places','Гол мөрөн, уулс, учралын газрууд'),t('Modern reference points help you picture the setting. They are not reconstructed borders, battle routes, or confirmed graves.','Орчныг төсөөлөхөд өнөөгийн лавлах цэгүүд тусална. Эдгээр нь сэргээн зурсан хил, байлдааны зам, батлагдсан булш биш.'))
    cid=control('select',t('Places in a chapter','Бүлгийн газрууд'),[0,*CHAPTERS],'places_chapter',format_func=chapter_label)
    locations=[p for p in DATA['places'] if not cid or cid in p['chapters']]
    if not locations:st.info(t('No mapped reference points for this chapter.','Энэ бүлэгт зурагласан лавлах газар байхгүй.'));return
    fig=go.Figure(go.Scattergeo(lon=[p['lon'] for p in locations],lat=[p['lat'] for p in locations],mode='markers+text',text=[loc(p['name']) for p in locations],textposition='top center',textfont={'size':14,'color':PAPER},marker={'color':GOLD,'size':11,'line':{'color':INK,'width':1}},hovertemplate='%{text}<br>%{lat:.2f}, %{lon:.2f}<extra></extra>'))
    fig.update_geos(projection_type='natural earth',showland=True,landcolor='#E2E8F0',showocean=True,oceancolor='#DBEAFE',showcountries=True,countrycolor='#94A3B8',coastlinecolor='#64748B',bgcolor='#F8FAFC',fitbounds='locations',resolution=110)
    fig.update_layout(height=460,paper_bgcolor='#FFFFFF',geo={'bgcolor':'#F8FAFC'},margin={'l':0,'r':0,'t':10,'b':0},font={'color':PAPER})
    st.plotly_chart(fig,use_container_width=True,config={'displayModeBar':False})
    st.caption(t('The base map loads online. The coordinates and descriptions below remain available if the map cannot load.','Суурь газрын зураг интернэтээс ачаална. Зураг нээгдэхгүй байсан ч доорх солбицол, тайлбар харагдана.'))
    pid=control('select',t('Read about a place','Газрын тухай унших'),[p['id'] for p in locations],'place_id',format_func=lambda p:loc(next(i for i in locations if i['id']==p)['name']))
    p=next(i for i in locations if i['id']==pid)
    if p.get('image_id') in IMAGE_BYTES:picture(p['image_id'],'picture landscape')
    small_card(loc(p['name']),loc(p['description']),f'{p["lat"]:.2f}, {p["lon"]:.2f} · '+t('Approximate reference','Баримжаа лавлах цэг'))
    evidence(p['sections'])
    for sid in p['source_ids']:
        source=next(s for s in DATA['sources'] if s['id']==sid)
        st.link_button(source['title'],source['url'])

def words_page():
    heading(t('THE LANGUAGE OF THE STORY','ӨГҮҮЛЭМЖИЙН ХЭЛ'),t('Words that open the book','Номын утгыг нээх үгс'),t('Simple definitions with section references. These notes explain usage in this learning collection, not every meaning a term has had.','Зүйлийн эшлэлтэй энгийн тайлбарууд. Эдгээр нь сургалтын цуглуулга дахь хэрэглээг тайлбарлах бөгөөд үгийн бүх цаг үеийн бүх утгыг хамрахгүй.'))
    query=st.text_input(t('Find a word','Үг хайх'),key=f'word_query_{lang}')
    cid=control('select',t('Chapter filter','Бүлгийн шүүлтүүр'),[0,*CHAPTERS],'word_chapter',format_func=chapter_label)
    found=[g for g in DATA['glossary'] if (not cid or cid in g['chapters']) and (not query or fold(query) in fold(json.dumps(g,ensure_ascii=False)))]
    if not found:st.info(t('No matching words.','Тохирох үг олдсонгүй.'))
    for g in found:
        categories={'title':t('Title','Цол'),'society':t('Society','Нийгэм'),'war':t('War','Дайн'),'belief':t('Belief','Итгэл үнэмшил'),'place':t('Place','Газар')}
        small_card(loc(g['term']),loc(g['definition']),categories[g['category']])
        evidence(g['sections'])

def quiz_page():
    heading(t('READ, RECALL & REFLECT','УНШ, САНА, ЭРГЭЦҮҮЛ'),t('A small quiz. A deeper reading.','Бяцхан сорил. Гүнзгий уншлага.'),
            t('Six questions per chapter, with explanations and source sections. Review mistakes separately from your full-quiz result.',
              'Бүлэг бүрт тайлбар, зүйлийн эшлэлтэй зургаан асуулт бий. Алдаагаа бүтэн сорилын дүнгээс тусад нь давтаарай.'))
    cid=control('select',t('Quiz chapter','Сорилын бүлэг'),list(CHAPTERS),'quiz_chapter',format_func=chapter_label)
    if st.button(t('Read this chapter first','Эхлээд энэ бүлгийг унших')):go_to('read',cid)
    render_quiz(CHAPTERS[cid])


def progress_page():
    heading(t('YOUR OWN PATH','ТАНЫ ЗАМ'),t('A little more, chapter by chapter','Бүлэг бүрээр бага багаар'),loc(DATA['about']['progress_note']))
    rows=progress_rows(DATA,progress,lang);full=[r for r in rows if r['complete']]
    a,b,c=st.columns(3)
    a.metric(t('Chapters read','Уншсан бүлэг'),f'{len(progress["completed"])}/12')
    b.metric(t('Full quizzes completed','Бүтэн өгсөн сорил'),f'{len(full)}/12')
    c.metric(t('Mistakes practised correctly','Зөв давтсан алдаа'),len(progress['reviewed']))
    st.caption(t('An older three-question export is kept as partial progress in the new six-question quiz. Answer the remaining questions to complete it.',
                 'Хуучин гурван асуулттай сорилын файлыг шинэ зургаан асуулттай сорилд дутуу ахиц болгон хадгална. Үлдсэн асуултад хариулж гүйцээнэ үү.'))
    fig=go.Figure(go.Bar(x=[str(r['chapter']) for r in rows],y=[r['score'] if r['score'] is not None else 0 for r in rows],
         marker_color=[GOLD if r['complete'] else '#B7791F' if r['score'] is not None else '#CBD5E1' for r in rows],
         customdata=[t('Not taken','Өгөөгүй') if r['score'] is None else f'{r["score"]}/{r["total"]} · '+t(f'{r["answered"]} answered',f'{r["answered"]} хариулсан') for r in rows],
         hovertemplate=t('Chapter ','Бүлэг ')+'%{x}<br>%{customdata}<extra></extra>'))
    fig.update_layout(height=300,yaxis={'title':t('Correct answers','Зөв хариулт'),'range':[0,6.5],'dtick':1,'gridcolor':'#E2E8F0'},
         xaxis={'title':t('Chapter','Бүлэг'),'dtick':1},paper_bgcolor='#FFFFFF',plot_bgcolor='#FFFFFF',font={'color':PAPER,'size':14},margin={'l':35,'r':15,'t':15,'b':40})
    st.plotly_chart(fig,use_container_width=True,theme=None,config={'displayModeBar':False})
    st.caption(t('Navy: full quiz. Amber: imported partial quiz. Gray: not taken. Practice corrections do not change this score.',
                 'Хар хөх: бүтэн сорил. Шаргал: оруулсан дутуу сорил. Саарал: өгөөгүй. Алдааны давталт энэ дүнг өөрчлөхгүй.'))
    frame=pd.DataFrame([{t('Chapter','Бүлэг'):r['chapter'],t('Title','Гарчиг'):r['title'],
         t('Reading','Уншлага'):t('Read','Уншсан') if r['read'] else t('Not marked','Тэмдэглээгүй'),
         t('Quiz','Сорил'):t('Not taken','Өгөөгүй') if r['score'] is None else f'{r["score"]}/{r["total"]}',
         t('Answered','Хариулсан'):r['answered']} for r in rows])
    st.dataframe(frame,hide_index=True,use_container_width=True)
    st.download_button(t('Export my progress','Үр дүнгээ татаж авах'),json.dumps(progress,ensure_ascii=False,indent=2),'Nuuts_Tovchoo_Progress.json','application/json')
    uploaded=st.file_uploader(t('Import a progress file','Үр дүнгийн файл оруулах'),type=['json'])
    if uploaded and st.button(t('Restore this progress','Энэ үр дүнг сэргээх')):
        try:restored=validate_progress(uploaded.getvalue(),DATA)
        except (ValueError,TypeError,KeyError,RecursionError):st.error(t('This is not a valid progress export from this app.','Энэ аппын зөв бүтэцтэй үр дүнгийн файл биш байна.'))
        else:
            st.session_state['learning']=restored
            for key in list(st.session_state):
                if key.startswith(('answer_','review_')):del st.session_state[key]
            st.rerun()


def sources_page():
    heading(t('READ WITH CURIOSITY','СОНИРХОН, НЯГТАЛЖ УНШАХ'),t('Where the story comes from','Өгүүлэмжийн эх сурвалж'),loc(DATA['about']['edition_note']))
    a,b=st.columns([1,2])
    with a:picture('manuscript')
    with b:
        st.subheader(t('A reading companion, with clear boundaries','Заагийг тодорхойлсон уншлагын хөтөч'))
        st.write(loc(DATA['about']['uncertainty']))
        st.write(t('The chapter guides are original educational retellings in simple English and modern Mongolian. They do not reproduce the full text of a modern translation. Legendary figures, later depictions, and modern landscapes are labelled.','Бүлгийн тайлбарууд нь энгийн англи, орчин цагийн монгол хэлээр бичсэн сургалтын зориулалттай өөрийн хураангуй өгүүлэмж юм. Орчин үеийн хөрвүүлгийн бүрэн эхийг хуулбарлаагүй. Домгийн дүр, хожуу үеийн дүрслэл, өнөөгийн байгалийн зургийг тэмдэглэсэн.'))
    for s in DATA['sources']:
        with st.container(border=True):
            st.markdown(f'**{s["title"]}**');st.write(loc(s['note']));st.link_button(t('Open source','Эх сурвалж нээх'),s['url'])
    st.subheader(t('Image credits','Зургийн эх сурвалж'))
    for iid,item in DATA['images'].items():
        with st.expander(loc(item['caption'])):
            st.write(item.get('creator',item.get('credit','')));st.write(item['license'])
            st.write(loc(item.get('description',item.get('date',''))))
            if item.get('changes'):st.write(item['changes'])
            if item.get('source_url'):st.link_button(t('Image source','Зургийн эх сурвалж')+' · '+loc(item['caption'])[:65],item['source_url'])
            if item.get('license_url'):st.link_button(t('Licence','Ашиглах нөхцөл')+' · '+loc(item['caption'])[:65],item['license_url'])
    coverage={'chapters':len(DATA['chapters']),'numbered_sections':282,'people':len(DATA['people']),'story_panels':sum(len(c['story']) for c in DATA['chapters']),'quiz_questions':sum(len(c['quiz']) for c in DATA['chapters']),'prediction_questions':len(DATA['chapters']),'places':len(DATA['places']),'glossary_terms':len(DATA['glossary']),'pictured_profiles':sum(p.get('image_id') in IMAGE_BYTES for p in DATA['people'])}
    st.download_button(t('Download the learning dataset','Сургалтын өгөгдөл татах'),json.dumps(DATA,ensure_ascii=False,indent=2),'Nuuts_Tovchoo_Learning_Data.json','application/json')
    with st.expander(t('Collection coverage','Цуглуулгын хамрах хүрээ')):st.json(coverage)


if page=='home':home()
elif page=='read':read_chapter()
elif page=='people':people_page()
elif page=='connections':connections()
elif page=='timeline':timeline()
elif page=='places':places_page()
elif page=='words':words_page()
elif page=='quiz':quiz_page()
elif page=='progress':progress_page()
elif page=='journey':journey()
elif page=='coverage':coverage_page()
elif page=='sources':sources_page()

if page not in ['home','sources']:
    with st.expander(t('Jump to a numbered section','Зүйлийн дугаараар очих')):
        section=st.number_input(t('Section number','Зүйлийн дугаар'),1,282,1,step=1,key='jump_section')
        st.caption(t('Opens the chapter guide containing this section; it does not display a verbatim transcription.','Тухайн зүйлийг багтаасан бүлгийн тайлбарыг нээнэ. Үгчилсэн бүрэн эх харуулахгүй.'))
        if st.button(t('Open its chapter','Холбогдох бүлгийг нээх')):go_to('read',chapter_of(int(section)))
st.markdown(f'<div class="footer">Нууц Товчооны Аялал · {t("Read with evidence. Leave room for questions.","Баримттай унш. Асуултад орон зай үлдээ.")}<br>{t("Original bilingual learning summaries · Portraits and landscapes credited · No account required","Хоёр хэлний сургалтын хураангуй · Зургийн эх сурвалжтай · Бүртгэл шаардахгүй")}<br>{t("Learning edition 3.0","Сургалтын 3.0 хувилбар")}</div>',unsafe_allow_html=True)
