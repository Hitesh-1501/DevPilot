from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math, textwrap, json, html

OUT=Path('docs/report/diagrams');OUT.mkdir(parents=True,exist_ok=True)
FONT='C:/Windows/Fonts/arial.ttf';BOLD='C:/Windows/Fonts/arialbd.ttf'
class Canvas:
    def __init__(self,name,w=1500,h=900):
        self.name=name;self.w=w;self.h=h;self.im=Image.new('RGB',(w,h),'white');self.d=ImageDraw.Draw(self.im);self.svg=[f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}"><rect width="100%" height="100%" fill="white"/>'];self.nodes={};self.specs={};self.edge_count=0
    def text(self,x,y,text,size=30,bold=False,anchor='mm'):
        font=ImageFont.truetype(BOLD if bold else FONT,size);self.d.text((x,y),text,font=font,fill='#17212b',anchor=anchor)
        a='middle' if anchor=='mm' else 'start';self.svg.append(f'<text x="{x}" y="{y+size*.32}" text-anchor="{a}" font-family="Arial" font-size="{size}" font-weight="{700 if bold else 400}">{html.escape(text)}</text>')
    def box(self,key,x,y,w,h,label,kind='rect'):
        self.nodes[key]=(x,y,w,h)
        self.specs[key]=(key,x,y,w,h,label,kind)
        if kind=='ellipse': self.d.ellipse((x,y,x+w,y+h),fill='#f6f8fa',outline='#334155',width=3);self.svg.append(f'<ellipse cx="{x+w/2}" cy="{y+h/2}" rx="{w/2}" ry="{h/2}" fill="#f6f8fa" stroke="#334155" stroke-width="3"/>')
        else: self.d.rectangle((x,y,x+w,y+h),fill='#f6f8fa',outline='#334155',width=3);self.svg.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="#f6f8fa" stroke="#334155" stroke-width="3"/>')
        lines=[]
        for line in label.split('\n'): lines.extend(textwrap.wrap(line,width=max(12,int(w/17))) or [''])
        for i,line in enumerate(lines): self.text(x+w/2,y+h/2+(i-(len(lines)-1)/2)*37,line,30,i==0)
    def line(self,pts,dash=False,arrow=True):
        self.d.line(pts,fill='#475569',width=3);self.svg.append('<polyline points="'+' '.join(f'{x},{y}' for x,y in pts)+'" fill="none" stroke="#475569" stroke-width="3"'+(' stroke-dasharray="8 6"' if dash else '')+'/>')
        if arrow:
            x,y=pts[-1];a,b=pts[-2];angle=math.atan2(y-b,x-a);tri=[(x,y),(x-15*math.cos(angle-.4),y-15*math.sin(angle-.4)),(x-15*math.cos(angle+.4),y-15*math.sin(angle+.4))];self.d.polygon(tri,fill='#475569');self.svg.append('<polygon points="'+' '.join(f'{a},{b}' for a,b in tri)+'" fill="#475569"/>')
    def edge(self,a,b,label=''):
        self.edge_count+=1
        x,y,w,h=self.nodes[a];X,Y,W,H=self.nodes[b]
        if y==Y and abs(x-X)>550:
            p=(x+w/2,y+h);q=(X+W/2,Y+H);gap=y+h+28+(self.edge_count%3)*10
            pts=[p,(p[0],gap),(q[0],gap),q]
        elif y==Y:
            p=(x+w if X>x else x,y+h/2);q=(X if X>x else X+W,Y+H/2)
            pts=[p,q]
        elif x==X and abs(y-Y)<400:
            pts=[(x+w/2,y+h if Y>y else y),(X+W/2,Y if Y>y else Y+H)]
        else:
            # Route through row/column gaps instead of through unrelated nodes.
            p=(x+w/2,y+h if Y>y else y);corridor=X+W+20+(self.edge_count%3)*10;gap=y+h+25+(self.edge_count%4)*10 if Y>y else y-25-(self.edge_count%4)*10
            pts=[p,(p[0],gap),(corridor,gap),(corridor,Y+H/2),(X+W,Y+H/2)]
        self.line(pts)
        if label:
            p,q=pts[0],pts[1];self.text((p[0]+q[0])/2,(p[1]+q[1])/2-14,label,23)
    def save(self):
        for spec in list(self.specs.values()):self.box(*spec)
        self.im.save(OUT/(self.name+'.png'),dpi=(300,300));(OUT/(self.name+'.svg')).write_text('\n'.join(self.svg)+ '</svg>',encoding='utf-8')

def grid(name,labels,edges,cols=3):
    rows=math.ceil(len(labels)/cols);c=Canvas(name,1500,rows*280+70)
    for i,(key,label) in enumerate(labels):c.box(key,40+(i%cols)*500,35+(i//cols)*280,420,200,label)
    for a,b,*label in edges:c.edge(a,b,label[0] if label else '')
    c.save()

grid('system_architecture',[('browser','Developer browser\nReact + TypeScript'),('api','FastAPI routers\nAuth and ownership'),('github','GitHub REST API\nOAuth / source / PR'),('pg','PostgreSQL\nSQLAlchemy repositories'),('service','Application services\nPlans / workflow / publish'),('redis','Redis\nOAuth state + handoff'),('graph','LangGraph + DevPilotState\nSpecialized agents'),('llm','LLMClient abstraction\nGemini or labeled mock'),('review','Human approval boundaries\nPlan / review / publication')],[('browser','api','REST'),('api','service'),('service','pg'),('api','github'),('api','redis'),('service','graph'),('graph','llm'),('review','service')])
grid('module_architecture',[('auth','Authentication\nOAuth + sessions'),('repos','Repository management\nOwnership + configuration'),('issues','Issue management\nSync + comments'),('analysis','AI issue analysis\nStructured findings'),('plan','Engineering planning\nHistory + approval'),('workflow','Workflow execution\nEvidence + task dispatch'),('coding','Proposal preparation\nInspection or code'),('publish','Review + publication\nDigests + remote checks'),('report','Reports + notifications\nPersisted projections')],[('auth','repos'),('repos','issues'),('issues','analysis'),('analysis','plan'),('plan','workflow'),('workflow','coding'),('coding','publish'),('publish','report')])
c=Canvas('use_cases',1500,1050);c.text(750,40,'Developer use cases within DevPilot',36,True)
c.d.ellipse((125,400,175,450),outline='#334155',width=3);c.svg.append('<circle cx="150" cy="425" r="25" fill="white" stroke="#334155" stroke-width="3"/>')
c.line([(150,450),(150,550)],arrow=False);c.line([(90,485),(210,485)],arrow=False);c.line([(150,550),(100,610)],arrow=False);c.line([(150,550),(200,610)],arrow=False)
c.text(150,650,'Developer',30,True)
for i,label in enumerate(['Sign in with GitHub','Select / configure repository','Synchronize and select issue','Generate analysis and plan','Approve or reject plan','Execute supported task','Inspect diff / review findings','Review and approve publication','View history and notifications']):
    key=str(i);x=400+(i%2)*550;y=100+(i//2)*180;c.box(key,x,y,470,125,label,kind='ellipse');c.line([(210,485),(x,y+62)],arrow=False)
c.save()
c=Canvas('dfd_context',1500,850)
c.box('user',20,280,360,200,'Developer\nIssue selection + decisions')
c.box('system',590,280,320,200,'0 DevPilot\nEngineering execution',kind='ellipse')
c.box('gh',1120,280,360,200,'GitHub\nSource / identity / PR')
c.box('provider',550,650,400,160,'Gemini provider\nStructured AI output')
c.line([(380,335),(590,335)]);c.text(485,310,'Selections',25)
c.line([(590,425),(380,425)]);c.text(485,450,'Saved outcomes',25)
c.line([(910,335),(1120,335)]);c.text(1015,310,'API requests',25)
c.line([(1120,425),(910,425)]);c.text(1015,450,'Source / results',25)
c.line([(700,480),(700,650)]);c.text(490,565,'Bounded context',25)
c.line([(800,650),(800,480)]);c.text(1015,565,'Untrusted model output',25)
c.save()
grid('dfd_level1',[('identity','1 Authenticate\nOAuth and session validation'),('repo','2 Synchronize\nRepositories + issues'),('plan','3 Analyze and plan\nValidated AI output'),('state','D1 PostgreSQL\nDurable project records'),('workflow','4 Prepare tasks\nPinned source + dependencies'),('publish','5 Review and publish\nSeparate approval'),('oauth','D2 Redis\nExpiring OAuth data'),('provider','External Gemini\nUntrusted model output'),('github','External GitHub\nSource and Git objects')],[('identity','repo'),('repo','plan'),('identity','oauth'),('repo','state'),('plan','state'),('plan','workflow'),('workflow','publish'),('publish','state'),('plan','provider'),('publish','github')])
grid('oauth_onboarding',[('start','User selects GitHub login'),('state','Store expiring OAuth state\nBind callback transaction'),('callback','GitHub callback\nValidate and consume state'),('exchange','Exchange code server-side\nRead account identity'),('session','Persist account + session\nOne-time frontend handoff'),('select','Select authorized repository'),('check','Validate branch / permissions\nSave configuration'),('normal','Enter normal application\nLater visits skip onboarding')],[('start','state'),('state','callback'),('callback','exchange'),('exchange','session'),('session','select'),('select','check'),('check','normal')],cols=2)
grid('analysis_planning',[('issue','Persist synchronized issue\nReported context'),('analysis','Analyze bounded issue context\nStructured schema validation'),('save','Save analysis version\nDo not invent source evidence'),('plan','Generate plan\nTasks / graph / testing strategy'),('validate','Validate IDs and cycles\nOptional unverified file paths'),('decision','Human plan decision\nApprove / reject'),('history','Read saved history\nNo regeneration on selection'),('start','Explicit workflow start\nCurrent approved plan only')],[('issue','analysis'),('analysis','save'),('save','plan'),('plan','validate'),('validate','decision'),('decision','start'),('history','save')],cols=2)
grid('agent_dependency',[('approved','Approved saved plan'),('repo','Repository Understanding\nBounded reads at pinned SHA'),('breakdown','Task Breakdown\nClassify and order tasks'),('coordinator','Coordinator\nSupported ready method only'),('inspect','Inspection\nSaved findings need review'),('code','Coding Agent\nValidated code proposal'),('clarify','Clarification\nNew approved plan required'),('next','Unlock dependent task\nOnly after prerequisite outcome'),('later','Explicit post-change action\nImpact / testing / review / docs')],[('approved','repo'),('repo','breakdown'),('breakdown','coordinator'),('coordinator','inspect'),('coordinator','code'),('coordinator','clarify'),('inspect','next'),('code','next'),('next','later')])

models=json.loads(Path('docs/report/work/schema.json').read_text())
for name,tables in [('er_identity',['users','github_accounts','repositories','user_sessions','notifications','project_configurations','issues','issue_analyses']),('er_workflow',['engineering_plans','workflow_runs','workflow_events','workflow_review_decisions','workflow_documentation_drafts','workflow_publications'])]:
    selected=[next(m for m in models if m['table']==t) for t in tables];c=Canvas(name,1500,math.ceil(len(selected)/3)*340+80)
    for i,m in enumerate(selected):
        fields=[('PK ' if f['pk'] else 'FK ')+f['name'] for f in m['fields'] if f['pk'] or f['fk']]
        label=m['table'].replace('workflow_documentation_drafts','workflow_documentation_\ndrafts')
        c.box(m['table'],25+i%3*500,35+i//3*340,440,280,label+'\n'+'\n'.join(fields))
    # Route each real relationship explicitly; cardinality labels fit in the
    # whitespace and never disappear beneath the entity boxes.
    if name=='er_identity':
        relationships=[([(465,175),(525,175)],(495,148),'1:1'),
          ([(965,175),(1025,175)],(995,148),'1:N'),
          ([(245,315),(245,375)],(300,347),'1:N'),
          ([(420,315),(420,342),(745,342),(745,375)],(625,325),'1:N'),
          ([(1245,315),(1245,375)],(1310,347),'1:0..1'),
          ([(1450,315),(1450,354),(490,354),(490,855),(465,855)],(1120,339),'1:N'),
          ([(465,855),(525,855)],(495,828),'1:N')]
    else:
        relationships=[([(465,175),(525,175)],(495,148),'1:N'),
          ([(965,175),(1025,175)],(995,148),'1:N'),
          ([(590,315),(590,337),(490,337),(490,515),(465,515)],(500,355),'1:0..1'),
          ([(745,315),(745,375)],(815,347),'1:0..1'),
          ([(900,315),(900,337),(1245,337),(1245,375)],(1100,322),'1:0..1')]
    for pts,_,_ in relationships:c.line(pts)
    for spec in list(c.specs.values()):c.box(*spec)
    for _,(x,y),label in relationships:
        f=ImageFont.truetype(FONT,23);width=c.d.textlength(label,font=f)
        c.d.rectangle((x-width/2-2,y-14,x+width/2+2,y+14),fill='white')
        c.svg.append(f'<rect x="{x-width/2-2}" y="{y-14}" width="{width+4}" height="28" fill="white"/>')
        c.text(x,y,label,23)
    c.text(750,c.h-20,'Maximum cardinalities shown; optional child rows may be absent. Cross-figure keys are listed.',23)
    # Already redrawn; save without another node layer covering cardinalities.
    c.im.save(OUT/(name+'.png'),dpi=(300,300));(OUT/(name+'.svg')).write_text('\n'.join(c.svg)+'</svg>',encoding='utf-8')

grid('coding_lifecycle',[('claim','Owner + current approved plan\nLock eligible task'),('scope','Verify scope and pinned SHA\nFetch trusted originals'),('generate','Coding Agent\nBounded structured proposal'),('validate','Validate syntax / paths / patch\nReject non-implementation'),('save','Persist proposal + verification\nAcceptance review required'),('diff','Human inspects unified diff\nOriginal / proposed line numbers'),('blocked','Missing specifications or scope\nClarify; never force edits'),('post','Explicit post-change review\nNo automatic publication')],[('claim','scope'),('scope','generate'),('generate','validate'),('validate','save'),('save','diff'),('scope','blocked'),('generate','blocked'),('diff','post')],cols=2)
c=Canvas('publication_sequence',1500,1110)
actors=['Developer','React UI','FastAPI service','PostgreSQL','GitHub']
for i,a in enumerate(actors):
 x=150+i*300;c.box(a,x-125,30,250,90,a);c.line([(x,120),(x,1050)],dash=True,arrow=False)
messages=[(0,1,'Approve engineering plan'),(1,2,'Approve plan API'),(2,3,'Save approved plan version'),(0,1,'Execute task; inspect proposal'),(1,2,'Execute / post-change APIs'),(2,3,'Persist proposal and review data'),(0,1,'Review decision + documentation'),(1,2,'Prepare publication intent'),(2,4,'Read permissions / pinned base'),(2,3,'Bind digest and draft version'),(0,1,'Separate final approval'),(1,2,'Approve then execute publication'),(2,4,'Create blobs / tree / commit / ref'),(2,4,'Create PR on isolated branch'),(2,3,'Save commit SHA + PR URL'),(2,1,'Return truthful saved outcome')]
for i,(a,b,text) in enumerate(messages):
 y=160+i*53;x=150+a*300;X=150+b*300;c.line([(x,y),(X,y)]);c.text((x+X)/2,y-17,text,28)
c.save()
grid('workflow_states',[('pending','pending\nPreparation not complete'),('running','running\nActive preparation / task claim'),('ready','ready_for_execution\nWaiting for explicit task action'),('completed','completed\nTask preparation finished'),('failed','failed\nPreparation failed'),('cancelled','cancelled\nTerminal stopped run'),('taskfail','Task failure or clarification\nRun retains saved evidence'),('retry','Eligible retry / new approved run\nNot a blind replay')],[('pending','running'),('running','ready'),('running','failed'),('ready','completed'),('ready','cancelled'),('running','cancelled'),('ready','taskfail'),('taskfail','retry'),('retry','ready')],cols=2)
grid('testing_review',[('proposal','Validated saved proposals'),('impact','Impact Analyzer\nEvidence + recommendations'),('test','Testing Agent\nPlan allowed checks'),('runner','Explicit isolated execution\nAllowed Python commands only'),('notrun','Unavailable / unsupported\nPersist not_run; no coverage'),('result','Actual command result\nPassed / failed / timeout'),('review','AI review + developer decision\nAdvisory versus human approval'),('publish','Publication gate\nFailed blocks; not_run acknowledged')],[('proposal','impact'),('impact','test'),('test','runner'),('test','notrun'),('runner','result'),('result','review'),('notrun','review'),('review','publish')],cols=2)
print('Generated',len(list(OUT.glob('*.png'))),'diagrams')
