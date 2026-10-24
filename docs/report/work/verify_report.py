"""Read-only report package, numbering, typography and cached-field checks."""
from pathlib import Path
from zipfile import ZipFile
from lxml import etree
from docx import Document
import pdfplumber, hashlib, json, re

ROOT=Path('docs/report')
MASTER=Path('C:/Users/Asus/Documents/DevPilotAI_resouces/Project_Report_Format_new.docx')
DOCX=ROOT/'final/DevPilot_Final_Year_Project_Report.docx'
PDF=ROOT/'final/DevPilot_Final_Year_Project_Report.pdf'
NS={'w':'http://schemas.openxmlformats.org/wordprocessingml/2006/main',
    'wp':'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing'}
q=lambda x:'{'+NS['w']+'}'+x
norm=lambda s:''.join(c.lower() for c in s if c.isalnum())
report={}
with ZipFile(MASTER) as a,ZipFile(DOCX) as b:
    report['master_sha256']=hashlib.sha256(MASTER.read_bytes()).hexdigest()
    report['logo_bytes_identical']=a.read('word/media/image1.png')==b.read('word/media/image1.png')
    source=etree.fromstring(a.read('word/document.xml'))
    doc=etree.fromstring(b.read('word/document.xml'))
    def anchor(root):
        a=root.find('.//wp:anchor',NS)
        return {k:etree.tostring(a.find('wp:'+k,NS)).decode().split('>')[-2:] for k in ['extent','positionH','positionV']}
    # Compare the actual dimensions/offset values, excluding namespace serialization.
    def anchor_values(root):
        a=root.find('.//wp:anchor',NS)
        return [(el.tag.split('}')[-1],dict(el.attrib),el.text) for name in ['extent','positionH','positionV'] for el in a.find('wp:'+name,NS).iter()]
    report['logo_anchor_identical']=anchor_values(source)==anchor_values(doc)
    def institutional_text(root):
        body=root.find('w:body',NS)
        return ''.join(''.join(e.xpath('.//w:t/text()',namespaces=NS)) for e in list(body)[:65])
    expected=institutional_text(source).replace('TITLE OF PROJECT','DevPilot — AI Engineering Execution Platform').replace('Name of Project Guide','Prof. Ashish Patil')
    students=['Hitesh Jitendra Badgujar — 24213006','Dwarkadhish Ravindra Kapse — 24213002','Umesh Dilip Jhurke — 23113064','','']
    for i,s in enumerate(students,1):expected=expected.replace(f'Name of Student {i}',s)
    report['institutional_fixed_text_preserved']=norm(expected)==norm(institutional_text(doc))
    report['template_opaque_parts']={n:a.read(n)==b.read(n) for n in ['word/theme/theme1.xml','word/numbering.xml','word/fontTable.xml','word/footnotes.xml','word/endnotes.xml','customXml/item1.xml']}
    all_text=' '.join(doc.xpath('//w:t/text()',namespaces=NS))
    report['forbidden_placeholder_tokens']=[s for s in ['PRN','TITLE OF PROJECT','Name of Student','Name of Project Guide','MANET','Error!','Update field'] if s.lower() in all_text.lower()]
    bookmarks={}
    for mark in doc.findall('.//w:bookmarkStart',NS):
        p=mark
        while p is not None and p.tag!=q('p'):p=p.getparent()
        if p is not None:
            style=p.find('w:pPr/w:pStyle',NS)
            bookmarks[mark.get(q('name'))]={'text':''.join(p.xpath('.//w:t/text()',namespaces=NS)),
                'style':style.get(q('val')) if style is not None else ''}
    stack=[];fields=[]
    for el in doc.iter():
        if el.tag==q('fldChar'):
            typ=el.get(q('fldCharType'))
            if typ=='begin':stack.append({'code':'','value':'','result':False})
            elif typ=='separate' and stack:stack[-1]['result']=True
            elif typ=='end' and stack:fields.append(stack.pop())
        elif el.tag==q('instrText') and stack:stack[-1]['code']+=el.text or ''
        elif el.tag==q('t') and stack:
            for f in stack:
                if f['result']:f['value']+=el.text or ''
    report['unclosed_fields']=len(stack)
    refs=[f for f in fields if re.search(r'\bPAGEREF\b',f['code'])]

D=Document(DOCX)
report['sections']=[{'size_inches':[round(s.page_width/914400,4),round(s.page_height/914400,4)],
  'margins_inches':{k:round(getattr(s,k)/914400,4) for k in ['top_margin','bottom_margin','left_margin','right_margin']}} for s in D.sections]
report['styles']={s.name:{'font':s.font.name,'pt':s.font.size.pt if s.font.size else None,
  'line_spacing':s.paragraph_format.line_spacing} for s in D.styles if s.name.startswith('Report ') or s.name in ['toc 1','toc 2','toc 3','table of figures','Chapter Label']}
report['table_headers_repeated']=all(t.rows[0]._tr.find('w:trPr/w:tblHeader',NS) is not None for t in D.tables[1:])
report['table_rows_no_split']=all(r._tr.find('w:trPr/w:cantSplit',NS) is not None for t in D.tables for r in t.rows)
report['figure_caption_count']=sum(p.style.name=='Report Caption' and p.text.startswith('Figure') for p in D.paragraphs)
report['table_caption_count']=sum(p.style.name=='Report Caption' and p.text.startswith('Table') for p in D.paragraphs)
abstract=next(D.paragraphs[i+1].text for i,p in enumerate(D.paragraphs) if p.text=='Abstract')
report['abstract_words']=len(abstract.split())
report['abstract_italic']=all(r.italic for p in D.paragraphs if p.text==abstract for r in p.runs)
with pdfplumber.open(PDF) as pdf:
    texts=[p.extract_text() or '' for p in pdf.pages]
    abstract_index=next(i for i,t in enumerate(texts) if t.startswith('Abstract\n'))
    report['pages']=len(pdf.pages)
    report['arabic_start_physical']=abstract_index+1
    report['logical_footer_pages']=[(p.crop((0,803,p.width,p.height)).extract_text() or '').split('\n')[-1].strip() for p in pdf.pages]
    report['empty_content_pages']=[i+1 for i,p in enumerate(pdf.pages) if i>1 and not p.crop((0,0,p.width,780)).extract_text()]
    report['out_of_bounds_text']=[]
    for i,p in enumerate(pdf.pages):
        if i<2:continue
        bad=[c for c in p.chars if c['text'].strip() and c['top']<780 and (c['x0']<105 or c['x1']>555 or c['bottom']>763)]
        if bad:report['out_of_bounds_text'].append({'page':i+1,'text':''.join(c['text'] for c in bad)})
    style_size={'ReportChapter':20,'ReportSection':18,'ReportSubsection':14,'ReportCaption':12,'IndexHeading':20,'AbstractHeading':14}
    field_checks=[]
    for f in refs:
        name=re.search(r'PAGEREF\s+(\S+)',f['code']).group(1)
        target=bookmarks.get(name,{})
        expected=norm(target.get('text',''))
        size=style_size.get(target.get('style'))
        if target.get('style','').startswith('IndexHeading'):size=20
        candidates=[]
        if expected and size:
            for i,p in enumerate(pdf.pages):
                if i<2 or (target['style'].startswith('Report') and i<abstract_index):continue
                chars=[c['text'] for c in p.chars if abs(c['size']-size)<.1 and ('Bold' in c['fontname'])]
                if expected in norm(''.join(chars)):candidates.append(i)
        actual=[report['logical_footer_pages'][i].strip() for i in candidates]
        field_checks.append({'bookmark':name,'target':target.get('text'),'cached':f['value'].strip(),
            'physical_candidates':[i+1 for i in candidates],'verified':f['value'].strip() in actual})
    report['index_fields_checked']=len(field_checks)
    report['index_failures']=[f for f in field_checks if not f['verified']]
    report['index_field_details']=field_checks
    report['pdf_field_errors']=[s for s in ['Error!','Reference source not found','Update field'] if any(s in t for t in texts)]
    report['docx_sha256']=hashlib.sha256(DOCX.read_bytes()).hexdigest()
    report['pdf_sha256']=hashlib.sha256(PDF.read_bytes()).hexdigest()
    (ROOT/'work/final-page-text.json').write_text(json.dumps(texts,ensure_ascii=False),encoding='utf-8')
(ROOT/'work/verification.json').write_text(json.dumps(report,indent=2),encoding='utf-8')
print(json.dumps({k:v for k,v in report.items() if k not in ['styles','index_field_details','logical_footer_pages']},indent=2))
