"""Hirelumo resume assessment prototype. Local-only; not an employer ATS."""
from __future__ import annotations
import argparse, json, re, sys
from pathlib import Path

SKILLS={
 'Python':['python'], 'SQL':['sql','postgresql','mysql','sqlite'], 'Excel':['excel','spreadsheets'],
 'Java':['java'], 'JavaScript':['javascript','typescript','node.js','nodejs'],
 'React':['react','react.js','reactjs'], 'Git':['git','github','gitlab'],
 'REST APIs':['rest api','restful','rest endpoints','http endpoints','api development'],
 'Pandas':['pandas'], 'Machine Learning':['machine learning','scikit-learn','pytorch','tensorflow'],
 'Docker':['docker','containerized','containerisation','containerization'],
 'AWS':['aws','amazon web services'], 'Linux':['linux'],
 'Power BI':['power bi','powerbi'], 'Tableau':['tableau'],
 'Testing':['unit testing','integration testing','pytest','selenium','test automation'],
 'C++':['c++'], 'Data structures':['data structures','algorithms','dsa'],
 'Communication':['stakeholder communication','technical presentation','client communication'],
}
ROLES={
 'Python Developer':['Python','Git','REST APIs','SQL','Testing'],
 'Data Analyst':['SQL','Excel','Python','Pandas','Power BI','Tableau'],
 'Backend Developer':['Python','Java','JavaScript','REST APIs','SQL','Git'],
 'Frontend Developer':['JavaScript','React','Git'],
 'QA Automation Engineer':['Testing','Python','Java','Git'],
 'Junior Data Engineer':['Python','SQL','Pandas','AWS','Docker'],
 'Machine Learning Engineer':['Python','Machine Learning','Pandas','SQL','Git'],
 'Cloud Support Associate':['Linux','AWS','Docker','Git'],
}
HEADINGS={'education':r'(?im)^\s*(education|academic qualifications|academics)\s*:?\s*$',
'experience':r'(?im)^\s*(experience|work experience|professional experience|internships?|employment history)\s*:?\s*$',
'projects':r'(?im)^\s*(projects|academic projects|personal projects|selected projects)\s*:?\s*$',
'skills':r'(?im)^\s*(skills|technical skills|core competencies|technologies)\s*:?\s*$'}

def extract(path: Path)->str:
    suf=path.suffix.lower()
    if suf=='.txt': return path.read_text(encoding='utf-8-sig')
    if suf=='.pdf':
        try: import pdfplumber
        except ImportError: raise RuntimeError('PDF support requires: pip install pdfplumber')
        with pdfplumber.open(str(path)) as doc: return '\n'.join((p.extract_text() or '') for p in doc.pages)
    if suf=='.docx':
        try: from docx import Document
        except ImportError: raise RuntimeError('DOCX support requires: pip install python-docx')
        d=Document(str(path));return '\n'.join([p.text for p in d.paragraphs]+[c.text for t in d.tables for r in t.rows for c in r.cells])
    raise RuntimeError('Supported files: .txt, .pdf, .docx')

def found_skills(text):
    lower=text.lower()
    return sorted(s for s,variants in SKILLS.items() if any(re.search(r'(?<![\w])'+re.escape(v)+r'(?![\w])',lower) for v in variants))

def assess(text):
    length=len(text.strip()); words=re.findall(r"\b[\w+#.-]+\b",text)
    if len(words)<45: return {'status':'insufficient_text','score':None,'reason':'Insufficient extractable text; inspect the original file or extraction.','word_count':len(words),'skills':found_skills(text),'checks':[],'roles':[]}
    email=bool(re.search(r'\b[\w.+-]+@[\w.-]+\.[A-Za-z]{2,}\b',text))
    phone=bool(re.search(r'(?<!\d)(?:\+?\d[\d ()-]{8,}\d)(?!\d)',text))
    headings={k:bool(re.search(p,text)) for k,p in HEADINGS.items()}
    bullets=len(re.findall(r'(?m)^\s*[-•*]\s+\S',text))
    dates=bool(re.search(r'\b(?:20\d\d|19\d\d)\b',text))
    impact=bool(re.search(r'\b(?:improv(?:ed|ement)|reduc(?:ed|tion)|increas(?:ed|e)|automat(?:ed|ion)|built|developed|implemented|delivered|optimized)\b',text,re.I))
    metrics=bool(re.search(r'(?<!\w)\d+(?:\.\d+)?\s*(?:%|percent|hours?|days?|users?|records?|x\b)',text,re.I))
    duplicate_ratio=1-len(set(l.lower().strip() for l in text.splitlines() if len(l.strip())>20))/max(1,len([l for l in text.splitlines() if len(l.strip())>20]))
    detected=found_skills(text)
    checks=[
     ('Extractable text',length>250,15,'Provide an accessible text-based PDF/DOCX rather than an image-only scan.'),
     ('Clear section headings',sum(headings.values())>=3,15,'Use explicit headings such as Education, Experience, Projects, and Skills.'),
     ('Contact email',email,8,'Include a professional contact email.'),
     ('Contact phone',phone,4,'Add a phone number if appropriate for your region.'),
     ('Experience or projects section',headings['projects'] or headings['experience'],12,'Describe projects or experience with specific contributions.'),
     ('Action-oriented descriptions',impact,12,'Explain what you built or accomplished using accurate action verbs.'),
     ('Evidence of outcomes',metrics,8,'Where genuine, quantify outcomes; never invent numbers.'),
     ('Relevant technical detail',len(detected)>=3,10,'Make real skills and technologies identifiable in context.'),
     ('Readable length',180<=len(words)<=1100,8,'Review overall length and remove repetition; appropriate length varies by career stage.'),
     ('Low repeated-line content',duplicate_ratio<.2,8,'Remove repeated lines and duplicated content.'),
    ]
    score=sum(weight for _,ok,weight,_ in checks if ok)
    roles=[]
    for role,req in ROLES.items():
        matched=[s for s in req if s in detected]; missing=[s for s in req if s not in detected]
        share=len(matched)/len(req)
        if share>=.60: tier='Strong alignment'
        elif share>=.30: tier='Worth exploring'
        else: tier='Growth pathway'
        roles.append({'role':role,'category':tier,'evidence':matched,'not_found':missing,'coverage':round(share,2)})
    roles.sort(key=lambda x:x['coverage'],reverse=True)
    return {'status':'assessed','score':score,'label':'Resume Health (prototype rubric, not ATS prediction)','word_count':len(words),'skills':detected,'checks':[{'name':n,'passed':ok,'weight':w,'recommendation':None if ok else tip} for n,ok,w,tip in checks],'roles':roles,'limitations':['Plain-text heuristic analysis; not semantic AI','Does not assess original visual PDF layout, columns or tables','Absent keyword does not prove absent skill','No fairness or predictive validity claims','Role suggestions reflect a small illustrative technology-role library']}

def jd_match(resume,jd):
    req=found_skills(jd); has=set(found_skills(resume)); matched=[s for s in req if s in has]
    return {'status':'indicative' if req else 'insufficient_skills_in_JD','required_skills_detected':req,'matched':matched,'not_evidenced':[s for s in req if s not in has],'skill_overlap':round(len(matched)/len(req),2) if req else None,'warning':'Skill overlap is not eligibility, recruiter ranking, or interview probability. Job requirements may be preferred, not mandatory.'}

def main():
    p=argparse.ArgumentParser(description='Local-only Hirelumo prototype; no data uploaded.');p.add_argument('resume');p.add_argument('--jd',help='Optional text/PDF/DOCX job description');p.add_argument('--output',help='Write report JSON');a=p.parse_args()
    try:
        resume=extract(Path(a.resume));report={'product':'Hirelumo','version':'0.1-local','health':assess(resume)}
        if a.jd:report['job_comparison']=jd_match(resume,extract(Path(a.jd)))
    except Exception as e:print('Error:',e,file=sys.stderr);return 1
    out=json.dumps(report,indent=2,ensure_ascii=False)
    if a.output:Path(a.output).write_text(out,encoding='utf-8');print('Written:',a.output)
    else:print(out)
    return 0
if __name__=='__main__':sys.exit(main())
