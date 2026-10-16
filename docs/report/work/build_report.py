from pathlib import Path
from copy import deepcopy
from zipfile import ZipFile
import re,json,hashlib,shutil
from docx import Document
from docx.shared import Inches,Pt,Cm,RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH,WD_BREAK,WD_LINE_SPACING,WD_TAB_ALIGNMENT,WD_TAB_LEADER
from docx.enum.section import WD_SECTION_START
from docx.enum.style import WD_STYLE_TYPE
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.enum.table import WD_TABLE_ALIGNMENT,WD_CELL_VERTICAL_ALIGNMENT
from docx.table import Table
from PIL import Image

ROOT=Path('docs/report');FINAL=ROOT/'final';FINAL.mkdir(parents=True,exist_ok=True)
MASTER=Path('C:/Users/Asus/Documents/DevPilotAI_resouces/Project_Report_Format_new.docx')
assert hashlib.sha256(MASTER.read_bytes()).hexdigest()=='977dcbf227e27f6852a6004169469dfd52b36e9c111305ef624076c939e07bdf'
COPY=ROOT/'work/template-working-copy.docx';shutil.copy2(MASTER,COPY)
d=Document(COPY);original=list(d.element.body);final_section=deepcopy(d.sections[-1]._sectPr);source_ack_table=deepcopy(original[77])
# Keep original cover, anchored logo and complete certificate XML in place.
for el in list(d.element.body)[65:]:d.element.body.remove(el)
d.element.body.append(final_section)
title='DevPilot — AI Engineering Execution Platform'
students=['Hitesh Jitendra Badgujar — 24213006','Dwarkadhish Ravindra Kapse — 24213002','Umesh Dilip Jhurke — 23113064']
for p in d.paragraphs:
    for r in p.runs:
        if 'TITLE OF PROJECT' in r.text:r.text=r.text.replace('TITLE OF PROJECT',title)
        if 'Name of Project Guide' in r.text:r.text=r.text.replace('Name of Project Guide','Prof. Ashish Patil')
        for i in range(1,6):
            if f'Name of Student {i}' in r.text:r.text=r.text.replace(f'Name of Student {i}',students[i-1] if i<=3 else '')
    # Names are editable slots; keep their paragraphs to preserve anchored layout.
    if any(x.split(' — ')[0] in p.text for x in students):
        for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(12)

def style(name,size=12,bold=False,base='Normal',align=WD_ALIGN_PARAGRAPH.JUSTIFY,indent=True,outline=None):
    s=d.styles[name] if name in d.styles else d.styles.add_style(name,WD_STYLE_TYPE.PARAGRAPH)
    s.base_style=d.styles[base];s.font.name='Times New Roman';s.font.size=Pt(size);s.font.bold=bold;s.font.color.rgb=RGBColor(0,0,0)
    pf=s.paragraph_format;pf.alignment=align;pf.line_spacing=1.5;pf.space_after=Pt(6);pf.space_before=Pt(0);pf.left_indent=Pt(0);pf.right_indent=Pt(0);pf.first_line_indent=Cm(1) if indent else Pt(0);pf.widow_control=True
    if outline is not None:
        o=OxmlElement('w:outlineLvl');o.set(qn('w:val'),str(outline));s.element.get_or_add_pPr().append(o);pf.keep_with_next=True;pf.space_before=Pt(12)
    return s
style('Report Body');style('Report First',indent=False)
style('Report Chapter',20,True,'Heading 1',WD_ALIGN_PARAGRAPH.LEFT,False,0)
style('Report Section',18,True,'Heading 2',WD_ALIGN_PARAGRAPH.LEFT,False,1)
style('Report Subsection',14,True,'Heading 3',WD_ALIGN_PARAGRAPH.LEFT,False,2)
style('Chapter Label',16,True,align=WD_ALIGN_PARAGRAPH.RIGHT,indent=False)
style('Index Heading',20,True,align=WD_ALIGN_PARAGRAPH.CENTER,indent=False,outline=0)
style('Abstract Heading',14,True,align=WD_ALIGN_PARAGRAPH.LEFT,indent=False)
style('Report Caption',12,True,align=WD_ALIGN_PARAGRAPH.CENTER,indent=False).font.name='Garamond'
style('Report Table',12,False,align=WD_ALIGN_PARAGRAPH.LEFT,indent=False).paragraph_format.line_spacing=1.0
d.styles['Report Table'].paragraph_format.space_after=Pt(0)
style('Report Code',9,False,align=WD_ALIGN_PARAGRAPH.LEFT,indent=False).font.name='Courier New'
d.styles['Report Code'].paragraph_format.line_spacing=1.0
style('Report Reference',12,False,align=WD_ALIGN_PARAGRAPH.JUSTIFY,indent=False)
d.styles['Report Reference'].paragraph_format.space_after=Pt(0)
d.styles['Report Reference'].paragraph_format.alignment=WD_ALIGN_PARAGRAPH.LEFT
style('Report Code Label',14,True,align=WD_ALIGN_PARAGRAPH.LEFT,indent=False)
for i in range(1,4):
    s=style(f'TOC {i}',12,i==1,align=WD_ALIGN_PARAGRAPH.LEFT,indent=False);s.paragraph_format.line_spacing=1.0;s.paragraph_format.space_after=Pt(0);s.paragraph_format.left_indent=Cm((i-1)*.45)

bookmark_id=100;manifest={'figures':[],'tables':[],'headings':[],'screenshots':[]};chapter=0;figs={};tables={}
def bookmark(p,name):
    global bookmark_id
    bookmark_id+=1;a=OxmlElement('w:bookmarkStart');a.set(qn('w:id'),str(bookmark_id));a.set(qn('w:name'),name);b=OxmlElement('w:bookmarkEnd');b.set(qn('w:id'),str(bookmark_id));p._p.insert(0,a);p._p.append(b)
def field(p,instruction,cached=''):
    r=p.add_run();begin=OxmlElement('w:fldChar');begin.set(qn('w:fldCharType'),'begin');r._r.append(begin)
    instr=OxmlElement('w:instrText');instr.set(qn('xml:space'),'preserve');instr.text=' '+instruction+' ';r._r.append(instr)
    sep=OxmlElement('w:fldChar');sep.set(qn('w:fldCharType'),'separate');r._r.append(sep);p.add_run(cached)
    end=OxmlElement('w:fldChar');end.set(qn('w:fldCharType'),'end');p.add_run()._r.append(end)
def footer(section,numbering='upperRoman',start=None):
    section.footer.is_linked_to_previous=False
    f=section.footer
    # Preserve institutional footer wording; page field is centered independently.
    for el in list(f._element):f._element.remove(el)
    p=f.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.line_spacing=1.0;p.paragraph_format.space_after=Pt(2)
    r=p.add_run('G H Raisoni College of Engineering and Management, Jalgaon');r.font.name='Times New Roman';r.font.size=Pt(9)
    p=f.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.space_after=Pt(0);p.paragraph_format.line_spacing=1.0
    field(p,'PAGE','1');
    for r in p.runs:r.font.name='Times New Roman';r.font.size=Pt(10)
    sp=section._sectPr
    for item in sp.findall(qn('w:pgNumType')):sp.remove(item)
    num=OxmlElement('w:pgNumType');num.set(qn('w:fmt'),numbering)
    if start is not None:num.set(qn('w:start'),str(start))
    sp.append(num);section.footer_distance=Inches(.35);section.header_distance=Inches(.35)
def geometry(s):
    s.page_width=Cm(21);s.page_height=Cm(29.7);s.top_margin=Inches(1);s.bottom_margin=Inches(1.15);s.left_margin=Inches(1.5);s.right_margin=Inches(.6)

# The trailing section is the source acknowledgement section. Its certificate
# predecessor keeps its original geometry and first-page suppression.
for el in final_section.findall(qn('w:headerReference'))+final_section.findall(qn('w:footerReference')):final_section.remove(el)
final_section=d.sections[-1]._sectPr
ack=d.sections[-1];geometry(ack);ack.different_first_page_header_footer=False;footer(ack,'upperRoman',1)
p=d.add_paragraph('Acknowledgement','Index Heading')
ack_text=[f'We express our sincere gratitude to all those who supported and guided our group project, {title}.',
'We are thankful to our project guide, Prof. Ashish Patil, for guidance and feedback throughout the project. Their support helped us refine the technical scope, implementation and presentation of the work.',
'We are grateful to the Head of Department and the Department of Computer Science and Engineering (Artificial Intelligence and Machine Learning), G H Raisoni College of Engineering and Management, Jalgaon, for the academic environment and support provided for this project.',
'We thank our families and friends for their encouragement and support.']
for t in ack_text:d.add_paragraph(t,'Report Body')
p=d.add_paragraph();p.paragraph_format.space_before=Pt(18)
# Keep the template's borderless spacer/name table, adapting its variable rows
# and width to the explicit report margins and the three supplied students.
d.element.body.insert(len(d.element.body)-1,source_ack_table)
ack_table=Table(source_ack_table,d._body)
for row in list(ack_table.rows)[3:]:source_ack_table.remove(row._tr)
ack_table.autofit=False
for column,width in zip(ack_table.columns,[2.47,3.7]):column.width=Inches(width)
for i,row in enumerate(ack_table.rows):
    no=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(no)
    for j,cell in enumerate(row.cells):cell.width=Inches([2.47,3.7][j])
    p=row.cells[1].paragraphs[0];p.text=students[i];p.style=d.styles['Report First'];p.alignment=WD_ALIGN_PARAGRAPH.LEFT

def index(title,instruction):
    h=d.add_paragraph(title,'Index Heading');h.paragraph_format.page_break_before=True;bookmark(h,'index_'+title.replace(' ','_'))
    if title=='Page Index':
        for label,target in [('Page Index','index_Page_Index'),('List of Figures','index_List_of_Figures'),('List of Tables','index_List_of_Tables'),('Abbreviations','index_Abbreviations'),('Nomenclature','index_Nomenclature')]:
            entry=d.add_paragraph(style='TOC 1');entry.add_run(label+'\t');entry.paragraph_format.tab_stops.add_tab_stop(Inches(6.1),WD_TAB_ALIGNMENT.RIGHT,WD_TAB_LEADER.DOTS);field(entry,'PAGEREF '+target,'')
    p=d.add_paragraph();field(p,instruction,'');p.paragraph_format.first_line_indent=Pt(0)
index('Page Index',r'TOC \h \z \t "Report Chapter,1,Report Section,2,Report Subsection,3,Index Heading,1,Abstract Heading,1"')
index('List of Figures',r'TOC \h \z \c "Figure"')
index('List of Tables',r'TOC \h \z \c "Table"')
p=d.add_paragraph('Abbreviations','Index Heading');p.paragraph_format.page_break_before=True;bookmark(p,'index_Abbreviations')

def add_table(headers,rows,caption=None,compact=False,colwidths=None):
    if caption:cap('Table',caption)
    t=d.add_table(rows=1,cols=len(headers));t.alignment=WD_TABLE_ALIGNMENT.CENTER;t.autofit=False
    # Adapt source's restrained academic table presentation, without a modern theme.
    widths=colwidths or ([1.25,4.92] if len(headers)==2 else [1.1,2.6,2.47] if len(headers)==3 else [.55,1.65,2.0,1.97])
    for c,w in zip(t.columns,widths):c.width=Inches(w)
    borders=OxmlElement('w:tblBorders')
    for side in ['top','left','bottom','right','insideH','insideV']:
        b=OxmlElement('w:'+side);b.set(qn('w:val'),'single');b.set(qn('w:sz'),'4');b.set(qn('w:color'),'888888');borders.append(b)
    t._tbl.tblPr.append(borders)
    for j,text in enumerate(headers):t.rows[0].cells[j].text=text
    repeat=OxmlElement('w:tblHeader');t.rows[0]._tr.get_or_add_trPr().append(repeat)
    for row in rows:
        cells=t.add_row().cells
        for c,text in zip(cells,row):c.text=text
    for i,row in enumerate(t.rows):
        no=OxmlElement('w:cantSplit');row._tr.get_or_add_trPr().append(no)
        for j,cell in enumerate(row.cells):
            cell.width=Inches(widths[j]);cell.vertical_alignment=WD_CELL_VERTICAL_ALIGNMENT.CENTER
            mar=OxmlElement('w:tcMar')
            for tag in ['top','left','bottom','right']:
                e=OxmlElement('w:'+tag);e.set(qn('w:w'),'40' if compact and tag in ['top','bottom'] else '85');e.set(qn('w:type'),'dxa');mar.append(e)
            cell._tc.get_or_add_tcPr().append(mar)
            for p in cell.paragraphs:
                p.style=d.styles['Report Table'];p.paragraph_format.keep_with_next=i==0
                for r in p.runs:r.bold=i==0
    d.add_paragraph().paragraph_format.space_after=Pt(0)
    return t

add_table(['Abbreviation','Meaning'],[(x.split('|')[0],x.split('|')[1]) for x in ['AI|Artificial Intelligence','API|Application Programming Interface','DAG|Directed Acyclic Graph','DFD|Data Flow Diagram','ER|Entity Relationship','JSON|JavaScript Object Notation','JWT|JSON Web Token','LLM|Large Language Model','OAuth|Open Authorization','PR|Pull Request','REST|Representational State Transfer','SHA|Secure Hash Algorithm','SQL|Structured Query Language','UML|Unified Modeling Language','UUID|Universally Unique Identifier']])
p=d.add_paragraph('Nomenclature','Index Heading');bookmark(p,'index_Nomenclature')
add_table(['Symbol','Meaning'],[('G = (V, E)','Approved task dependency graph; vertices are task IDs and edges are prerequisites.'),('S','Pinned source commit identifier used for repository evidence.'),('D','Digest binding the validated proposal to later review/publication.'),('v','Optimistic documentation version in the publication lifecycle.')])
abstract_section=d.add_section(WD_SECTION_START.NEW_PAGE);geometry(abstract_section);footer(abstract_section,'decimal',1)
d.add_paragraph('Abstract','Abstract Heading').paragraph_format.space_after=Pt(24)
abstract='DevPilot is an AI Engineering Execution Platform for controlled GitHub issue workflows. It combines a React frontend, FastAPI services, PostgreSQL persistence, Redis authentication state and LangGraph orchestration. Structured agents analyze issues, prepare engineering plans, inspect bounded repository evidence and generate reviewable code proposals. Human plan approval precedes execution, while a separate digest-bound approval controls GitHub publication. The implementation distinguishes AI suggestions, fetched source evidence, validated patches, unexecuted tests and human review. Deterministic tests cover ownership, dependencies, idempotency, patch integrity and publication safeguards. A documented live demonstration published one harmless Markdown file through an isolated pull request. General Kotlin runtime acceptance, broader private-repository validation and persistent knowledge learning remain limitations or future work. The project demonstrates traceable AI-assisted engineering without claiming unrestricted autonomy or correctness from code generation alone.'
assert len(abstract.split())<=150
p=d.add_paragraph(abstract,'Report First')
for r in p.runs:r.italic=True
d.add_paragraph('Keywords: AI-assisted engineering; GitHub; LangGraph; code proposals; human approval; traceability.','Report First')

def cap(kind,text):
    counter=figs if kind=='Figure' else tables;counter[chapter]=counter.get(chapter,0)+1;n=counter[chapter]
    p=d.add_paragraph(style='Report Caption');p.paragraph_format.keep_with_next=kind=='Table';p.add_run(f'{kind} {chapter}.');field(p,f'SEQ {kind} '+('\\r 1 ' if n==1 else '')+'\\* ARABIC',str(n));p.add_run(' '+text)
    key=f'{kind}_{chapter}_{n}';bookmark(p,key);manifest['figures' if kind=='Figure' else 'tables'].append({'number':f'{chapter}.{n}','title':text,'bookmark':key})
    return p
def image(path,caption,is_screen=False):
    im=Image.open(path);w,h=im.size;maxw=6.1;maxh=5.8 if is_screen else 4.7
    height=min(maxh,maxw*h/w);width=height*w/h
    p=d.add_paragraph();p.alignment=WD_ALIGN_PARAGRAPH.CENTER;p.paragraph_format.first_line_indent=Pt(0);p.paragraph_format.keep_with_next=True;p.paragraph_format.space_after=Pt(0)
    p.add_run().add_picture(str(path),width=Inches(width),height=Inches(height));cap('Figure',caption)
    if is_screen:manifest['screenshots'].append(str(path))

def heading(text,level):
    global chapter
    if level==1:
        m=re.match(r'(\d+) ',text)
        if m:
            chapter=int(m[1]);p=d.add_paragraph(f'Chapter {chapter}','Chapter Label');p.paragraph_format.keep_with_next=True;p.paragraph_format.page_break_before=True
        p=d.add_paragraph(text,'Report Chapter')
        if not m:p.paragraph_format.page_break_before=True
        if m:
            border=OxmlElement('w:pBdr');b=OxmlElement('w:bottom');b.set(qn('w:val'),'single');b.set(qn('w:sz'),'18');b.set(qn('w:space'),'6');border.append(b);p._p.get_or_add_pPr().append(border)
    else:p=d.add_paragraph(text,'Report Section' if level==2 else 'Report Subsection')
    if level==2 and re.match(r'^[ABC] ',text):chapter=text[0]
    bookmark(p,f'heading_{len(manifest["headings"])+1}');manifest['headings'].append({'text':text,'level':level})
    return p

lines=(ROOT/'work/report_content.md').read_text(encoding='utf-8').splitlines();i=0;first=True
while i<len(lines):
    line=lines[i].strip();i+=1
    if not line:continue
    if line.startswith('#'):
        level=len(line)-len(line.lstrip('#'));heading(line[level:].strip(),level);first=True
    elif line.startswith('@TABLE '):
        title2=line[7:];headers=[x.strip() for x in lines[i].split('|')];i+=1;rows=[]
        while lines[i].strip()!='@END':rows.append([x.strip() for x in lines[i].split('|')]);i+=1
        i+=1;add_table(headers,rows,title2);first=False
    elif line.startswith('@FIG '):
        name,caption=line[5:].split('|',1);image(ROOT/'diagrams'/(name.strip()+'.png'),caption.strip());first=False
    elif line.startswith('@SCREEN '):
        name,caption=line[8:].split('|',1);image(Path(name.strip()),caption.strip(),True);first=False
    elif line.startswith('@CODE '):
        d.add_paragraph(line[6:],'Report Code Label');code=[]
        while lines[i].strip()!='@END':code.append(lines[i]);i+=1
        i+=1;p=d.add_paragraph('\n'.join(code),'Report Code');p.paragraph_format.keep_together=True;first=False
    elif line.startswith('@AUTO '):
        if line=='@AUTO API_INVENTORY':
            routes=json.loads((ROOT/'work/routes.json').read_text());add_table(['Method','Path'],[(r['method'],r['path']) for r in routes], 'Complete current API route inventory',compact=True,colwidths=[.8,5.37])
        else:
            add_table(['Evidence','Location'],[('Application source','frontend/src; backend/app; ai; github'),('Schema and migrations','backend/app/models; backend/alembic/versions'),('Current task verification','docs/sprint/day-10/section-06/TASK_02_START_AND_TASK_HANDLING.md'),('Publication demonstration','docs/sprint/day-9-1/README.md'),('Requirements and history','DevPilotAI_resouces requirements, rules and Week 1–5 records')], 'Report source inventory')
        first=True
    else:
        p=d.add_paragraph(line,'Report First' if first else 'Report Body');first=False
        if chapter==8 and line.startswith('['):p.style=d.styles['Report Reference']
        if line.startswith('['):
            for r in p.runs:r.italic=True

d.core_properties.title=title;d.core_properties.author='Hitesh Jitendra Badgujar; Dwarkadhish Ravindra Kapse; Umesh Dilip Jhurke';d.core_properties.subject='Final-year project report, academic year 2026–2027';d.core_properties.comments=''
settings=d.settings.element;update=OxmlElement('w:updateFields');update.set(qn('w:val'),'true');settings.append(update)
target=FINAL/'DevPilot_Final_Year_Project_Report.docx';d.save(target)
(ROOT/'work/manifest.json').write_text(json.dumps(manifest,indent=2),encoding='utf-8')
# Retain opaque template parts byte-for-byte where python-docx does not need edits.
preserve=['word/media/image1.png','customXml/item1.xml','customXml/itemProps1.xml','customXml/_rels/item1.xml.rels','word/endnotes.xml','word/footnotes.xml','word/theme/theme1.xml','word/numbering.xml','word/fontTable.xml','word/webSettings.xml','docProps/custom.xml']
with ZipFile(MASTER) as master,ZipFile(target) as output:
    entries={n:output.read(n) for n in output.namelist()}
    for n in preserve:
        if n in entries:entries[n]=master.read(n)
with ZipFile(target,'w',compression=8) as output:
    for n,data in entries.items():output.writestr(n,data)
print('REPORT',target,'figures',len(manifest['figures']),'tables',len(manifest['tables']),'headings',len(manifest['headings']),'words',len((ROOT/'work/report_content.md').read_text(encoding='utf-8').split()))
