"""Conservative role-family gate for candidate-facing recommendations.
Prototype only; specific eligibility remains unverified.
"""
import re
ROLE_FAMILIES = {
    'data': {'titles': ('data analyst','data scientist','analytics','data engineer','business intelligence'), 'evidence': ('sql','pandas','power bi','data analysis','machine learning')},
    'software': {'titles': ('software engineer','software developer','python developer','backend developer','backend engineer','sde'), 'evidence': ('python','java','javascript','rest api','backend','software development')},
    'ml': {'titles': ('ml engineer','machine learning engineer','ai engineer','data scientist','ml researcher'), 'evidence': ('machine learning','pytorch','tensorflow','scikit-learn','neural network','cnn')},
    'automation': {'titles': ('automation engineer','qa automation','test engineer','sdet'), 'evidence': ('automation','test automation','pytest','selenium','testing')},
    'cloud': {'titles': ('devops','site reliability','sre','cloud engineer','platform engineer'), 'evidence': ('devops','kubernetes','docker','cloud infrastructure','terraform','deployment')},
    'design': {'titles': ('product designer','ui designer','ux designer'), 'evidence': ('user experience','user interface','figma','product design','ux research')},
    'marketing': {'titles': ('marketing','growth','brand','content strategist'), 'evidence': ('marketing','campaign','growth experiment','seo','advertising')},
}
def role_affinity(title: str, resume_text: str) -> dict:
    role=(title or '').casefold(); text=(resume_text or '').casefold()
    families=[(family,meta) for family,meta in ROLE_FAMILIES.items() if any(term in role for term in meta['titles'])]
    if not families:return {'plausible':False,'family':'unclassified','reason':'Role family not established; no automatic recommendation.'}
    # A title like Data Scientist overlaps the data and ML categories; require genuine signals in either.
    for family,meta in families:
        signals=[term for term in meta['evidence'] if re.search(r'(?<!\w)'+re.escape(term)+r'(?!\w)',text)]
        if len(signals)>=2:
            return {'plausible':True,'family':family,'reason':'Relevant resume evidence: '+', '.join(signals[:3])}
    return {'plausible':False,'family':families[0][0],'reason':'Insufficient resume evidence for this job family.'}
