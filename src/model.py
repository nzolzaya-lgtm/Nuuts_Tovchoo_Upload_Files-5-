import json
import math
import random
import unicodedata

APP_ID = "nuuts-tovchoo-journey-v1"


CHAPTER_RANGES = [(1,68),(69,103),(104,126),(127,147),(148,169),(170,185),(186,197),(198,208),(209,229),(230,246),(247,264),(265,282)]


def localize(value, lang="en"):
    return value.get(lang, value.get("en", "")) if isinstance(value, dict) else str(value)


def fold(value):
    return "".join(c for c in unicodedata.normalize("NFKD", str(value)).casefold() if not unicodedata.combining(c))


def chapter_of(section):
    if not isinstance(section, int) or isinstance(section, bool) or not 1 <= section <= 282:
        raise ValueError("Section must be an integer from 1 to 282")
    return next(i for i,(a,b) in enumerate(CHAPTER_RANGES,1) if a <= section <= b)


def search_people(people, query="", chapter=0):
    needle = fold(query).strip()
    return [p for p in people if (not chapter or chapter in p["chapters"]) and
            (not needle or needle in fold(" ".join([*p["name"].values(),*p.get("aliases",[]),*p["role"].values(),*p["bio"].values()])))]


def chapter_relationships(data, chapter=0, person=None, types=None):
    edges = [e for e in data["relationships"] if (not chapter or chapter in e["chapters"]) and
             (not types or e["type"] in types)]
    if person:
        edges = [e for e in edges if person in (e["source"],e["target"])]
    return edges


def graph_positions(ids, edges, family=False):
    """Deterministic layouts; family levels use only direct parent edges."""
    ids = sorted(set(ids))
    if not ids: return {}
    if not family:
        n=len(ids)
        return {pid:(math.cos(2*math.pi*i/n), math.sin(2*math.pi*i/n)) for i,pid in enumerate(ids)}
    levels={pid:0 for pid in ids}
    for _ in range(len(ids)):
        changed=False
        for e in edges:
            if e["type"]=="parent" and e["source"] in levels and e["target"] in levels:
                new=levels[e["source"]]+1
                if new>levels[e["target"]]: levels[e["target"]]=new;changed=True
        if not changed: break
    if max(levels.values(),default=0)>=len(ids): raise ValueError("Cyclic parent relationships")
    result={}
    for level in sorted(set(levels.values())):
        row=[pid for pid in ids if levels[pid]==level]
        for i,pid in enumerate(row): result[pid]=((i-(len(row)-1)/2)*2, -level*2)
    return result


def score_quiz(questions, answers):
    if any(q["id"] not in answers or answers[q["id"]] is None for q in questions):
        raise ValueError("Answer every question first")
    for q in questions:
        a=answers[q["id"]]
        if not isinstance(a,int) or isinstance(a,bool) or not 0<=a<len(q["options"]["en"]):
            raise ValueError("Invalid answer")
    return sum(answers[q["id"]]==q["correct"] for q in questions)


def empty_progress():
    return {"app":APP_ID,"version":2,"completed":[],"quiz":{},"reviewed":[]}


def validate_progress(raw, data):
    if not isinstance(raw,(bytes,str)) or len(raw.encode('utf-8') if isinstance(raw,str) else raw)>100_000:
        raise ValueError("Progress file is too large or invalid")
    try:value=json.loads(raw)
    except (ValueError,RecursionError,UnicodeError) as exc:raise ValueError('Invalid progress JSON') from exc
    if not isinstance(value,dict) or value.get("app")!=APP_ID or type(value.get('version')) is not int or value['version'] not in (1,2):
        raise ValueError("Choose a progress export from this app")
    completed=value.get("completed",[])
    if not isinstance(completed,list) or any(type(c) is not int or not 1<=c<=12 for c in completed):
        raise ValueError("Invalid completed chapters")
    result=empty_progress();result["completed"]=sorted(set(completed))
    quizzes=value.get("quiz",{})
    if not isinstance(quizzes,dict): raise ValueError("Invalid quiz history")
    chapters={str(c["id"]):c for c in data["chapters"]}
    for cid,item in quizzes.items():
        if cid not in chapters or not isinstance(item,dict) or not isinstance(item.get("answers"),dict):
            raise ValueError("Invalid quiz history")
        questions={q['id']:q for q in chapters[cid]['quiz']}
        answers=item['answers']
        if not answers or not set(answers).issubset(questions):raise ValueError('Invalid question IDs')
        for qid,answer in answers.items():
            if type(answer) is not int or not 0<=answer<len(questions[qid]['options']['en']):raise ValueError('Invalid answer')
        result['quiz'][cid]=quiz_result(list(questions.values()),answers)
    reviewed=value.get('reviewed',[])
    valid_ids={q['id'] for c in data['chapters'] for q in c['quiz']}
    if not isinstance(reviewed,list) or any(not isinstance(qid,str) or qid not in valid_ids for qid in reviewed):
        raise ValueError('Invalid practice history')
    result['reviewed']=sorted(set(reviewed))
    return result


def progress_rows(data, progress, lang):
    return [{"chapter":c["id"],"title":localize(c["title"],lang),"read":c["id"] in progress["completed"],
             "score":progress["quiz"].get(str(c["id"]),{}).get("score"),"total":len(c["quiz"]),
             "answered":len(progress['quiz'].get(str(c['id']),{}).get('answers',{})),
             "complete":progress['quiz'].get(str(c['id']),{}).get('complete',False)} for c in data["chapters"]]


def quiz_result(questions, answers):
    valid={q['id']:q for q in questions}
    if not set(answers).issubset(valid):raise ValueError('Unknown question')
    for qid,answer in answers.items():
        if type(answer) is not int or not 0<=answer<len(valid[qid]['options']['en']):raise ValueError('Invalid answer')
    return {'answers':dict(answers),'score':sum(answer==valid[qid]['correct'] for qid,answer in answers.items()),
            'total':len(questions),'complete':len(answers)==len(questions)}


def merge_progress(current, saved, data):
    current=validate_progress(json.dumps(current),data)
    saved=validate_progress(json.dumps(saved),data)
    saved['completed']=sorted(set(saved['completed'])|set(current['completed']))
    saved['quiz'].update(current['quiz'])
    saved['reviewed']=sorted(set(saved['reviewed'])|set(current['reviewed']))
    return saved


def ordered_quiz(questions, seed):
    rng=random.Random(seed)
    result=[]
    for q in questions:
        options=list(range(len(q['options']['en'])))
        rng.shuffle(options)
        result.append((q,options))
    rng.shuffle(result)
    return result


def missed_questions(questions, progress, cid):
    answers=progress['quiz'].get(str(cid),{}).get('answers',{})
    return [q for q in questions if q['id'] in answers and answers[q['id']]!=q['correct']]


def chapter_links(data, person_ids=None, chapter_ids=None):
    people=[p for p in data['people'] if person_ids is None or p['id'] in person_ids]
    chapters=[c for c in data['chapters'] if chapter_ids is None or c['id'] in chapter_ids]
    return people,chapters,[[int(c['id'] in p['chapters']) for c in chapters] for p in people]


def selected_person(event, valid_ids):
    if not isinstance(event,dict):return None
    selection=event.get('selection',{})
    if not isinstance(selection,dict):return None
    points=selection.get('points',[])
    if not isinstance(points,list) or not points or not isinstance(points[-1],dict):return None
    candidate=points[-1].get('customdata')
    if isinstance(candidate,list) and len(candidate)==1:candidate=candidate[0]
    return candidate if isinstance(candidate,str) and candidate in valid_ids else None

