"""From the repository root, run .venv/Scripts/python.exe docs/review/build.py.
Save completed forms under another name before rebuilding. Tested with Windows Calibri."""
import sys, json, io, base64
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.lib.colors import HexColor
from reportlab.lib.utils import simpleSplit,ImageReader
import numpy as np
here=Path(__file__).resolve().parent
root=here.parents[1]
sys.path.insert(0,str(root))
from engine import analyze
bear=json.loads((root/'ml/metrics.json').read_text())
lab=json.loads((root/'datasets/BNUT/benchmark.json').read_text())
assert bear['pooled']['confusion']==[[276,8],[86,118]]
assert lab['confusion']==[[23,0,0,2],[0,28,0,0],[0,0,30,0],[95,0,1,190]]
w,h=595,842
c=Canvas(str(here/'Mock-2-dossier.pdf'),pagesize=(w,h),invariant=1)
c.setTitle('ThermoGuard • Mock 2 technical dossier')
c.setAuthor('ThermoGuard project')
for code,file in [('r','calibri'),('b','calibrib')]:
    fm.registerFont(TTFont(code,'C:/Windows/Fonts/'+file+'.ttf'))
ink='#201F34'; muted='#55536D';violet='#6746B6';light='#F1EDFF';coral='#FF7852';pale='#F5F5F9';white='#FFFFFF'
def rect(x,y,l,t,color):
    c.setFillColor(HexColor(color));c.rect(x,h-y-t,l,t,fill=1,stroke=0)
def label(x,y,s,size=12,font='r',color=ink):
    end=x+fm.stringWidth(s,font,size)
    assert end<575,(s,end)
    c.setFillColor(HexColor(color));c.setFont(font,size)
    c.drawString(x,h-y,s)
def body(y,s,x=42,width=510,size=12.6,gap=17,color=ink,maxy=778):
    for row in simpleSplit(s,'r',size,width):
        label(x,y,row,size,'r',color)
        assert y<=maxy,(y,maxy,row)
        y+=gap
    return y
def head(y,s):label(42,y,s,18,'b')
def begin(n,k,title):
    rect(42,35,14,14,coral)
    label(67,47,'THERMOGUARD    /    MOCK 2',11,'b',ink)
    label(449,47,'19 DECEMBER 2026',10,'b',muted)
    rect(42,63,511,1,'#DEDBE8')
    label(42,96,k.upper(),11,'b',violet)
    label(42,135,title,29,'b')
    rect(42,793,511,1,'#DEDBE8')
    label(42,813,'RAIT    /    COMPUTER SCIENCE AND ENGINEERING',10,'b',muted)
    label(490,813,f'{n:02d}    /    11',10,'b',violet)
def call(y,title,s):
    rect(42,y,511,92,light);rect(42,y,4,92,violet)
    label(57,y+24,title,14,'b',violet);body(y+44,s,57,482,12,15,maxy=y+84)
def table(y,rows,col,ht=34,sz=11.7):
    xx=[42]+col+[553]
    for i,row in enumerate(rows):
        rect(42,y,511,ht,ink if not i else (pale if i%2 else '#FAFAFC'))
        for j,string in enumerate(row):
            f='b' if i==0 or j==0 else 'r'
            lines=simpleSplit(str(string),f,sz,xx[j+1]-xx[j]-16)
            assert len(lines)*(sz+1.5)<=ht-4,(row,lines,ht)
            for z,sub in enumerate(lines):
                label(xx[j]+8,y+ht/2+sz*.31+(z-(len(lines)-1)/2)*(sz+1.5),sub,sz,f,white if i==0 else ink)
        y+=ht
    return y
def field(name,x,y,width,height):
    c.acroForm.textfield(name=name,tooltip=name,x=x,y=h-y-height,width=width,height=height,
        textColor=HexColor(ink),fillColor=HexColor(pale),borderWidth=0,fontName='Helvetica',
        fontSize=10,fieldFlags='multiline' if height>=40 else '',maxlen=int((width-10)/6)*(int(height/14) if height>=40 else 1))
def image(src,x,y,width,height):
    c.drawImage(ImageReader(src),x,h-y-height,width,height)
def link(y,s,url):
    label(42,y,s,11.6,'b',violet);c.linkURL(url,(42,h-y-3,550,h-y+11),relative=0)
def line(x,y,xx,yy,color=violet):
    c.setStrokeColor(HexColor(color));c.setLineWidth(1.1);c.line(x,h-y,xx,h-yy)
def arrow(x,y,xx,yy):
    line(x,y,xx,yy);dx=np.sign(xx-x);dy=np.sign(yy-y)
    for side in (-1,1):line(xx,yy,xx-5*dx+3*dy*side,yy-5*dy+3*dx*side)
def box(x,y,t,s):
    rect(x,y,150,62,light)
    label(x+10,y+23,t,13,'b',violet);label(x+10,y+43,s,10.8)

rect(0,0,w,272,ink)
label(42,48,'THERMOGUARD    /    MAJOR PROJECT    /    MOCK 2',12,'b','#D8C8FF')
label(42,121,'Induction motor thermal',40,'b',white)
label(42,167,'fault detection',40,'b',white)
label(42,220,'Technical dossier and individual review record',19,'r','#D8C8FF')
rect(42,253,120,5,coral)
label(42,311,'Ramrao Adik Institute of Technology',20,'b')
label(42,335,'Department of Computer Science and Engineering   /   B.Tech   /   19 December 2026',12,'r',muted)
for x,l,s in [(42,316,'Student name'),(371,182,'Roll number')]:
    label(x,382,s,12,'b',violet);field(s,x,395,l,32)
label(42,459,'Project guide and designation',12,'b',violet);field('Guide',42,471,511,32)
head(552,'Can a hot region identify a faulty bearing?')
body(583,'A thermal camera measures the visible scene. A bearing label describes a component. In one healthy-bearing image, the whole scene reaches 73.20 °C while the center third peaks at 39.63 °C. This difference changes the alert and shows why the inspection region matters.')
call(676,'Review scope','The Windows application supports local screening, recorded experiments and two research classifiers. Physical camera accuracy and transfer to an unfamiliar motor still need laboratory validation.')
c.showPage()

begin(2,'01   /   Scope and requirements','What the review can verify')
body(174,'The RAIT circular dated 3 November 2026 assigns six marks to each area below. The five areas total 30 marks. The internal scheme lists 15 marks for Mock 2 and a separate 15 for the project report.')
table(238,[['Review area','Evidence to present','Pages'],
['Detailed design and analysis','Data flow, UML sequence, algorithms, design comparisons and acceptance criteria','3-5'],
['Implementation and tools','Local application, dataset browser, session records and exported inspection','3-6'],
['Testing and results','Named test cases, held-out results, failure analysis and field plan','6-8'],
['Safety, society and sustainability','Impact measures, ethics, standards guidance and SDG targets','9'],
['Demo and contribution','Live walkthrough, individual evidence log and repository review','10']],[200,481],46)
head(555,'Requirements traceability')
table(573,[['ID','Acceptance criterion','Implementation','Check'],
['R1','Separate display pixels from °C','app.py, engine.py','test_library_frame_modes'],
['R2','Apply the chosen region first','app.py','test_roi'],
['R3','Warn at a 20 °C contrast','engine.py','test_rise'],
['R4','Isolate each run in its CSV','app.py, SQLite','test_session_boundaries'],
['R5','Hide a stale HTTP reading','app.py','test_stale_source'],
['R6','Reject unrelated bearing inputs','ml/__init__.py','test_unrelated_input']],[82,277,391],28,10.9)
c.showPage()

begin(3,'02   /   Architecture','Where each input goes')
body(174,'A single FastAPI process serves the React dashboard and handles data on the same computer. The operator controls the source and reviews results. The system sends no commands to the motor.')
head(241,'Level 1 data flow')
box(42,260,'E1   Operator','Files, stream or study')
box(222,260,'P1   Decode','OpenCV, NumPy, flyr')
box(403,260,'P2   Screen','Rules or bearing model')
box(403,364,'P3   Record','Readings and events')
box(222,364,'D1   SQLite','Sessions and settings')
box(42,364,'P4   Review','React, CSV and PDF')
arrow(192,291,222,291);arrow(372,291,403,291);arrow(478,322,478,364)
arrow(403,395,372,395);arrow(222,395,192,395);arrow(117,364,117,322)
label(128,346,'Results',10,'b',muted);label(485,346,'Frame',10,'b',muted)
body(455,'The inspection PDF combines the latest in-memory preview with stored readings. Fault Lab uses a separate path. It selects a held-out model for an indexed BNUT image and returns class scores and an explanation directly to the browser.',size=12.2)
head(533,'Why these tools?')
table(550,[['Choice','Alternative','Decision and cost'],
['SQLite','Remote database','Local review works offline. Multiple operators would need separate access controls.'],
['Linear models','Deep network','Small labelled studies and CPU inference favor an inspectable baseline. Complex patterns may be missed.'],
['Fixed image thirds','Object detection','No trained detector is required. Region names cannot certify the component position.'],
['Local dashboard','Hosted service','No site network is needed after setup. The operator remains responsible for storage and backup.']],[172,289],45,11.1)
c.showPage()

begin(4,'03   /   Implementation','How the application records a frame')
head(181,'UML sequence for a library inspection')
for x,name in [(90,'React'),(222,'FastAPI'),(364,'Engine'),(505,'SQLite')]:
    rect(x-46,201,92,30,ink);label(x-33,221,name,12,'b',white)
    c.setDash(3,3);line(x,231,x,524,'#B2ADC2');c.setDash()
for y,x,xx,s in [(266,90,222,'1   POST analyze'),(306,222,364,'2   Crop and screen'),(346,364,222,'3   Return metrics'),(386,222,505,'4   Commit reading and session counters'),(426,222,90,'5   Confirm request'),(466,90,222,'6   GET state'),(506,222,90,'7   Render latest data')]:
    arrow(x,y,xx,y);label(min(x,xx)+6,y-8,s,10.7,'b')
body(554,'For the live demonstration, send POST /api/data/FLIR0730/analyze?mode=thermal from the dashboard. The server reads the stored grid. Choosing visual mode sends the image through a separate brightness and bearing path.')
head(635,'Session boundaries')
body(660,'A new source cancels the previous worker. The server checks its token again before storing a result. An alert records the start of an issue, a change of status or a change of limits during an issue. Acknowledgement records review only.')
body(734,'When a Celsius HTTP feed stops sending data for over five seconds, the current reading disappears. The report endpoint refuses a stale inspection. See test_stale_source.',color=muted,size=11.8)
c.showPage()
begin(5,'04   /   Thermal calculations','The chosen region changes the alert')
body(173,'For a selected Celsius grid T, peak P = max(T), mean = sum(T) / pixel count and spatial contrast D = P - percentile(T, 75). Apply the first matching rule before rounding.')
table(215,[['Priority','Demonstration rule','Status'],
['1','P at or above 90 °C','Critical'],['2','P at or above 70 °C','Warning'],['3','D at or above 20 °C','Warning'],['4','All three comparisons fail','Normal']],[137,394],27)
head(390,'One healthy-bearing frame, two inspection regions')
grid=np.loadtxt(root/'samples/flir_healthy.csv',delimiter=',')
for j,(name,fieldgrid) in enumerate([('Full frame',grid),('Center third',grid[:,53:106])]):
    out=analyze(fieldgrid,dict(warning=70,critical=90,rise=20))
    x=42+260*j
    rect(x,412,251,165,'#0E0821')
    l=165*fieldgrid.shape[1]/120
    image(io.BytesIO(base64.b64decode(out['image'].split(',')[1])),x+(251-l)/2,412,l,165)
    label(x,600,name+'   /   '+out['status'],13,'b',violet)
    label(x,620,f"Peak {out['peak']:.2f} °C     Contrast {out['contrast']:.2f} °C",11.8)
body(648,'FLIR0730 [1]. The right-edge heat source falls outside the center third. The camera spot near the housing reads 38.0 °C. All three readings can coexist.',size=11.8,gap=15)
call(689,'Interpretation limit','A reflection or one noisy pixel can move the peak. These thresholds illustrate software behavior. Visual inputs use brightness points and receive Review. Their colors cannot establish a Celsius value.')
c.showPage()

begin(6,'05   /   Verification','Which tests passed?')
label(42,180,'29 / 29',31,'b',violet);label(163,179,'automated tests passed in the local review run',15,'b')
body(216,'Repeat from the project root with .venv/Scripts/python.exe -m unittest discover -v. The figures describe this software build. They cannot establish camera accuracy.')
table(263,[['Level','Named check','Observed result'],
['Unit','test_limits','Uniform fields at 69.9, 70 and 90 °C returned Normal, Warning and Critical.'],
['Unit','test_rise','One 50 °C cell among 63 cells at 30 °C triggered a contrast warning.'],
['Integration','test_library_frame_modes','FLIR0730 returned temperature data in thermal mode and a model score in visual mode.'],
['Integration','test_roi','A six-column fixture gave left, center and right peaks of 22, 44 and 88 °C.'],
['Integration','test_session_boundaries','Switching input produced distinct session IDs. A filtered CSV excluded the prior session.'],
['Integration','test_stale_source','A simulated six-second lapse hid the reading and blocked PDF export with HTTP 409.'],
['Study replay','test_all_images_and_confusion','All 369 file hashes and predicted classes matched the benchmark. 368 pixel arrays were unique.']],[130,314],43,10.8)
head(645,'Field validation remains open')
body(672,'Use a supervised lab setup and a calibrated reference. Record emissivity, ambient temperature, camera distance, motor ID, operating time and load. Compare spot errors across repeated runs against a tolerance approved before testing.')
body(744,'Reserve complete motors and dates for the final evaluation. Record false alerts per operating hour, missed events and time to first alert. Replay speed cannot supply these measures.',size=11.4,gap=15,color=muted)
c.showPage()

begin(7,'06   /   Bearing study [1]','Load changes the prediction')
body(175,'A logistic regression model uses 40 grayscale features from a fixed 7 × 8 crop grid after masking 16 reticle cells. Its score comes from the fitted weights and intercept. Treat it as an uncalibrated model score.')
for i,(f,s) in enumerate([('healthy','Healthy bearing   /   FLIR0730'),('corroded','Corroded bearing   /   FLIR0510')]):
    x=42+261*i
    image(str(root/'ml'/'examples'/(f+'.jpg')),x,238,200,150)
    label(x,410,s,11.7,'b',violet)
body(442,'Train on two loads and hold out the third. Repeat for all three loads. The dashboard uses the model trained on no-load and full-load frames. Its medium-load examples are held out.',size=12)
table(490,[['Test load','Healthy correct','Corroded correct','Accuracy'],
['None','89 / 90','0 / 76','53.6%'],['Medium','80 / 82','76 / 79','96.9%'],['Full','107 / 112','42 / 49','92.5%'],['Pooled','276 / 284','118 / 204','80.7%']],[151,282,433],29)
body(659,'Corrosion recall = 118 / 204 = 57.8%. False alarm fraction = 8 / 284 = 2.8%.',size=12.2)
call(687,'Why the pooled accuracy needs context','Every no-load corrosion example was missed. A separate model using only the left margin reached 68.1% balanced accuracy, suggesting framing or background cues. A healthy label cannot clear a motor for use.')
c.showPage()
begin(8,'07   /   Fault Lab [2, 3]','Errors behind a four-class score')
body(175,'The BNUT study groups 11 condition folders into four classes. A class-weighted logistic regression model uses 16 × 12 color cells from a fixed crop. Fault Lab checks each file against the study before using its held-out model.')
body(244,'Four folds divide each folder in numeric filename order. Training excludes matching pixel hashes and the two neighbors on either side of a held-out block. Related images from the same motor may remain. All 369 frames contribute, including a duplicate pair.')
head(325,'Reference labels in rows and predictions in columns')
table(349,[['Reference','Healthy','Fan','Rotor','Stator'],*[[lab['labels'][i],*row] for i,row in enumerate(lab['confusion'])]],[202,290,378,465],32)
head(553,'Different metrics favor different decisions')
table(570,[['Method','Accuracy','Balanced accuracy','Macro F1'],
['Always predict stator','77.5%','25.0%','21.8%'],['Four-class model','73.4%','89.6%','77.5%']],[209,304,448],30)
call(686,'95 stator faults were classified as healthy','The majority rule wins on raw accuracy because 286 of 369 images show winding faults. Balanced accuracy averages recall across classes. The explanation colors show contributions to the score difference between the top two classes.')
c.showPage()

begin(9,'08   /   Responsible use','How to assess impact')
body(174,'Maintenance staff could use flagged frames to prioritize an inspection. The same system could waste time through unnecessary calls or give false confidence when it misses a fault. Both outcomes need measurement.')
table(247,[['Aspect','Design response','Measure in a pilot'],
['Safety','Keep alerts advisory. A supervisor reviews readings alongside existing protection procedures.','Missed incidents and stale readings per run.'],
['Society','Show reference labels, failure cases and visible alert text alongside sound.','How often operators interpret the status correctly.'],
['Economy','Estimate net value as avoided downtime cost minus inspection, equipment and energy costs.','Hours of downtime and cost per confirmed event.'],
['Environment','Compare equal production loads. Include energy used by the monitoring computer.','kWh per unit of output and kg of discarded parts.'],
['Ethics','Keep data local. Obtain permission before capturing a site. Limit access to reports and retain study credits.','Review data ownership, access and retention dates.']],[137,384],50,11.1)
head(584,'Standards guide the validation plan')
body(610,'ISO 18434-1 [4] provides thermography guidance. Record measurement conditions and selected regions. IEC 60034-1 [5] addresses motor rating and performance. Compare results with the actual duty and rating data. No conformity assessment has been performed.',size=12.1,gap=16)
call(689,'Sustainable Development Goals','SDG 9.4 [6] motivates measuring industrial resource efficiency. SDG 12.5 [7] motivates checking whether timely repair reduces waste. No measured energy, waste or financial savings are claimed.')
c.showPage()

begin(10,'09   /   Solo presentation','Live review and contribution log')
body(175,'The student reported no corrections from Mock 1. This is an individual project. Show the local source repository, explain the design and demonstrate the application after setup.')
table(220,[['Demonstration','What the panel can inspect'],
['1   Start locally','Run start.bat. Show the six FLIR groups and the separate BNUT study folder.'],
['2   Compare regions','Select FLIR0730 in thermal mode. Compare full and center regions. Restore the full region.'],
['3   Exercise alerts','Run the normal and heated simulations. Acknowledge the critical alert and export the session CSV and inspection PDF.'],
['4   Explain a failure','Open Fault Lab and filter errors. Show the reference and predicted classes and explain the colored regions.'],
['5   Show evidence','Open the code and test log. Discuss the zero no-load corrosion recall and the field validation plan.']],[195],41,11.3)
head(506,'Individual evidence record')
body(530,'Record only work personally performed. Include a date, decision, test or result and a file or commit reference. AI assistants helped generate code, analysis and documents. Identify what you checked independently.',size=11.8,gap=15)
for i,s in enumerate(['Design and data decisions','Implementation and integration','Testing, rehearsal and open questions']):
    y=595+66*i
    label(42,y,s,11.4,'b',violet)
    field('Entry '+str(i+1)+' '+s,42,y+7,511,43)
c.showPage()

begin(11,'10   /   Reproduction and references','Evidence behind the review')
body(175,'The source archive, image folders and derived measurements are available locally. After setup, the review can run without a network. Links below identify the original publications and standards.')
head(247,'Data and attribution')
body(273,'[1] V. V. Kulkarni, M. Kundu and J. B. Simha (2026). Induction Motor-Thermal Images, version 2. Mendeley Data. CC BY 4.0. Derived outputs include temperature grids, analysis overlays, replay videos and model weights.',size=11.8,gap=15)
link(326,'Dataset DOI   10.17632/pymtdhfzbj.2','https://doi.org/10.17632/pymtdhfzbj.2')
body(359,'[2] M. Najafi, Y. Baleghi and S. M. Mirimani (2023). Thermal image of equipment (Induction Motor), version 3. Mendeley Data. CC BY 4.0. The project groups study labels and derives features, model weights and explanation overlays.',size=11.8,gap=15)
link(412,'Dataset DOI   10.17632/m4sbt8hbvk.3','https://doi.org/10.17632/m4sbt8hbvk.3')
body(445,'[3] M. Najafi, Y. Baleghi, S. A. Gholamian and S. M. Mirimani (2020). Fault Diagnosis of Electrical Equipment through Thermal Imaging and Interpretable Machine Learning Applied on a Newly-introduced Dataset. ICSPIS, pp. 1-7.',size=11.8,gap=15)
link(498,'Paper DOI   10.1109/ICSPIS51611.2020.9349599','https://doi.org/10.1109/ICSPIS51611.2020.9349599')
head(540,'Guidance and targets')
link(567,'[4]  ISO 18434-1:2008   /   Thermography, general procedures','https://www.iso.org/standard/41648.html')
link(591,'[5]  IEC 60034-1:2026   /   Rotating electrical machines, rating and performance','https://webstore.iec.ch/en/publication/89961')
link(615,'[6]  UN Sustainable Development Goal 9   /   Target 9.4','https://sdgs.un.org/goals/goal9')
link(639,'[7]  UN Sustainable Development Goal 12   /   Target 12.5','https://sdgs.un.org/goals/goal12')
call(683,'Reproduce the experiments in a working copy','Use the project Python environment. Run python -m ml.train and python -m ml.train_bnut. Compare ml/metrics.json and datasets/BNUT/benchmark.json with pages 7 and 8. Training replaces the local models and results.')
c.showPage()
c.save()

