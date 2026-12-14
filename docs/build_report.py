"""Run python docs/build_report.py after training. Uses ReportLab and installed fonts."""
import base64, io, json, sys
from pathlib import Path
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.utils import ImageReader
from reportlab.lib.colors import HexColor as color
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import simpleSplit

here = Path(__file__).resolve().parent
root = here.parent
sys.path.insert(0, str(root))
from engine import demo, analyze
metrics = json.loads((root/'ml/metrics.json').read_text())
W,H = 595,842
c=Canvas(str(here/'ThermoGuard.pdf'), pagesize=(W,H), invariant=1)
c.setTitle('ThermoGuard | Induction motor thermal fault detection')
c.setAuthor('ThermoGuard project team')
ink,accent,muted,paper,coral = '#122F38','#006F65','#49636B','#EDF5F3','#BD4726'
regular,bold='Helvetica','Helvetica-Bold'
if Path('C:/Windows/Fonts/calibri.ttf').exists():
    for f in ['calibri','calibrib']:
        pdfmetrics.registerFont(TTFont(f,f'C:/Windows/Fonts/{f}.ttf'))
    regular,bold='calibri','calibrib'

def box(x,y,w,h,shade=paper):
    c.setFillColor(color(shade))
    c.rect(x,H-y-h,w,h,fill=1,stroke=0)

def line(x,y,s,size=12,face=regular,tone=ink):
    assert x+pdfmetrics.stringWidth(s,face,size)<W-21,s
    c.setFillColor(color(tone))
    c.setFont(face,size)
    c.drawString(x,H-y,s)

def para(y,s,x=45,w=505,size=12.3,step=17,tone=ink):
    for row in simpleSplit(s,regular,size,w):
        line(x,y,row,size,regular,tone)
        y+=step
    return y

def page(n,section,title):
    box(45,35,14,14,accent)
    line(67,47,'THERMOGUARD    /    MOTOR CONDITION MONITORING',10,bold,accent)
    line(485,47,f'REPORT   /   0{n}',10,bold,muted)
    box(45,63,505,1,'#CADBD9')
    line(45,99,section.upper(),11,bold,accent)
    line(45,139,title,29,bold)
    box(45,792,505,1,'#CADBD9')
    line(45,812,'INDUCTION MOTOR THERMAL FAULT DETECTION',9,bold,muted)
    line(459,812,'LAB PROTOTYPE',9,bold,muted)

def head(y,s):
    line(45,y,s,17,bold)

def note(y,title,body):
    box(45,y,505,92)
    box(45,y,3,92,accent)
    line(59,y+23,title,13,bold,accent)
    end=para(y+43,body,59,475,11.8,15)
    assert end<=y+92,(title,end-y)

def table(y,rows,cols,gap=30):
    for i,row in enumerate(rows):
        box(45,y,505,gap,ink if not i else (paper if i%2 else '#F7FAFA'))
        for j,s in enumerate(row):
            face=bold if not i or not j else regular
            assert pdfmetrics.stringWidth(s,face,11.5) < (cols+[550])[j+1]-cols[j],s
            line(cols[j],y+gap/2+4,s,11.5,face,'#FFFFFF' if not i else ink)
        y+=gap

def image(path,x,y,w,h):
    c.drawImage(ImageReader(path),x,H-y-h,width=w,height=h)

box(0,0,W,256,ink)
line(45,59,'THERMOGUARD     /     FINAL-YEAR PROJECT',13,bold,'#7DE1C7')
line(45,132,'Induction motor thermal',41,bold,'#FFFFFF')
line(45,181,'fault detection',41,bold,'#FFFFFF')
line(45,222,'Infrared imaging, bearing classification and temperature alerts',15,regular,'#D5F1EB')
for key,label,y,height in [('college','College or university',304,32),
                           ('department','Department',378,32),
                           ('students','Team members and roll numbers',452,125),
                           ('guide','Project guide and designation',620,32),
                           ('year','Academic year',694,32)]:
    line(45,y,label,13,bold,accent)
    c.acroForm.textfield(name=key,tooltip=label,x=45,y=H-y-height-10,
                         width=505,height=height,borderWidth=0,fillColor=color(paper),
                         textColor=color(ink),fontSize=12,maxlen=450 if key=='students' else 86,
                         fieldFlags='multiline' if key=='students' else '')
c.showPage()
page(1,'Final-year project   /   Abstract','Induction motor thermal fault detection')
para(176,'Can a thermal monitoring system flag abnormal heating while distinguishing a measured temperature from an image-based suspicion? This study tests both tasks separately.')
for i,hot in enumerate([False,True]):
    r=analyze(demo(hot,0),dict(warning=70,critical=90,rise=20))
    x=45+i*258
    image(io.BytesIO(base64.b64decode(r['image'].split(',')[1])),x,229,247,139)
    line(x,388,f"0{i+1}    {r['status']}    /    {r['peak']:.1f} °C peak",12,bold,accent if not hot else coral)
para(411,'Figure 1. Simulated Celsius fields at t = 0 s. The left-end patch tests the alert logic. Both views use generated data, so neither establishes real motor performance.',size=11,step=14,tone=muted)
head(474,'Study design')
para(498,'ThermoGuard accepts temperature matrices and visual frames. A threshold engine flags a high peak or strong local contrast. A separate logistic regression experiment asks whether thermal JPEGs distinguish healthy and corroded bearing conditions when the test load is absent from training.')
head(593,'Principal finding')
para(617,'In 488 public images, the classifier missed every corrosion example under no load. Results improved under medium and full load. A second classifier also learned from the image margin, suggesting that the camera setup or surroundings may influence predictions.')
note(686,'Scope of the prototype','Use the system to review unusual frames and inspect the evidence behind an alert. A surface image alone cannot establish the underlying fault. Physical motor performance and temperature accuracy remain unverified.')
c.showPage()

page(2,'01   /   System design','From input to inspection record')
para(173,'Each input follows a path based on the units the source can provide. The browser displays the selected frame, a location marker and a history of readings.')
for i,(label,title,copy) in enumerate([
    ('01','Acquisition','CSV grid or HTTP feed in °C, uploaded JPEG, recorded video, USB video or generated test frames.'),
    ('02','Frame analysis','OpenCV locates the peak. Numeric grids retain their units. Display images provide brightness only.'),
    ('03','Interpretation','Apply thresholds to Celsius grids. Check eligible stills against a fixed-view bearing classifier.'),
    ('04','Storage and review','FastAPI serves the dashboard. SQLite retains readings for the alert log, acknowledgement and exports.')]):
    y=225+i*81
    box(45,y,505,72,paper if i%2==0 else '#F5F7F7')
    line(58,y+43,label,20,bold,accent)
    line(96,y+42,title,13,bold)
    assert para(y+23,copy,231,303,11.8,15)<=y+72
    if i<3: box(69,y+72,2,9,accent)
head(582,'Hardware boundary')
para(607,'A standard USB camera passes display frames. For quantitative use, a camera adapter must supply an entire calibrated Celsius grid through /api/frame. A camera-specific SDK must handle raw counts, scale, offsets and invalid pixels before transmission.')
note(686,'What the operator can preserve','Export the current inspection as a PDF and the reading history as CSV. Keep the original file, camera configuration, motor identity, operating load and reference measurements alongside those exports.')
c.showPage()

page(3,'02   /   Quantitative method','How a frame becomes an alert')
para(174,'Let T be the matrix of surface temperatures with N valid pixels. The engine rejects non-finite entries. It computes the following quantities before applying any display colours.')
table(224,[
    ['Quantity','Calculation','Interpretation'],
    ['Peak P','max(T)','Highest measured value'],
    ['Mean','sum(T) / N','Includes the background'],
    ['Baseline B','75th percentile of T','Upper quartile of this frame'],
    ['Contrast D','P - B','Spatial difference in °C'],
    ['Peak position','argmax(T)','Image coordinates of a maximum']
],[56,185,336])
head(438,'Decision order')
para(462,'The following demonstration settings define reproducible boundary tests. The first matching row determines the state. A value exactly on a threshold counts as a match.')
table(505,[
    ['Priority','Condition','Result'],
    ['1','P >= 90 °C','Critical'],
    ['2','P >= 70 °C','Warning'],
    ['3','D >= 20 °C','Warning'],
    ['4','All other valid Celsius frames','Normal']
],[56,175,410],29)
para(671,'These example limits have no universal significance. Validate them for each motor and load.',size=11,tone=muted)
note(686,'Visual input follows a separate rule','For a display frame, grayscale brightness spans 0 to 100. Contrast uses percentage points. A marker can land on a white label or reflection. A colour palette can reverse brightness order, so peak temperature remains unavailable.')
c.showPage()

page(4,'03   /   Bearing study','Learning from thermal images')
para(176,'The public Induction Motor-Thermal Images collection [1] contains 488 distinct JPEG frames. Each folder gives the bearing condition and load. These are image counts. Successive frames may describe the same experiment.')
for i,(name,label) in enumerate([('healthy','Healthy   /   HML / FLIR0730.jpg'),('corroded','Corroded   /   CML / FLIR0510.jpg')]):
    x=45+i*258
    image(str(root/'ml/examples'/f'{name}.jpg'),x,234,247,185.25)
    line(x,439,label,11,bold)
para(460,'Figure 2. Medium-load images from Kulkarni, Kundu and Simha [1]. Reproduced at reduced size under CC BY 4.0. Differences in framing could reveal the label.',size=10.8,step=14,tone=muted)
head(516,'Feature extraction')
para(539,'From each original 640 x 480 frame, the classifier selects columns 336 to 503 and rows 120 to 311, indexed from zero. It averages grayscale brightness into a 7 x 8 grid, excludes 16 cells around the overlay and scales the remaining 40 values to the interval [0, 1].')
head(614,'Model and validation')
para(637,'Class-weighted logistic regression fits a linear score z = w · x + b. A positive score predicts corrosion. The displayed score 1 / (1 + exp(-|z|)) has no field calibration.')
note(686,'One load held out at a time','Train on two load groups and evaluate on the third. Rotate this choice three times. The dashboard uses the model trained on no-load and full-load frames. It checks image dimensions and logo similarity, which cannot guarantee correct camera alignment.')
c.showPage()

page(5,'04   /   Results','The model missed corrosion at no load')
para(174,'Of 204 corrosion frames, the model identified 118. The breakdown below shows why the pooled accuracy alone would give an incomplete view of performance.')
rows=[['Test load','Healthy','Corroded','Correct','Accuracy','Balanced¹']]
for key,label in [('NL','No load'),('ML','Medium'),('FL','Full'),('pooled','Combined')]:
    m=metrics[key]
    (tn,fp),(fn,tp)=m['confusion']
    rows.append([label,str(tn+fp),str(fn+tp),str(tn+tp),f"{m['accuracy']:.1%}",f"{m['balanced_accuracy']:.1%}"])
table(214,rows,[56,157,235,320,393,474])
line(45,382,'¹ Balanced accuracy gives equal weight to healthy recall and corrosion recall.',10.8,regular,muted)
head(421,'Corrosion recall by held-out load')
for i,(key,label) in enumerate([('NL','No load'),('ML','Medium'),('FL','Full')]):
    y=440+35*i
    fn,tp=metrics[key]['confusion'][1]
    frac=tp/(fn+tp)
    line(45,y+14,label,12,bold)
    box(136,y,285,16,'#E1E9E8')
    box(136,y,max(2,285*frac),16,accent if tp else coral)
    line(432,y+14,f'{frac:.1%}   ({tp}/{tp+fn})',12,bold,accent if tp else coral)
head(571,'What the errors reveal')
para(595,'The classifier flagged eight healthy frames incorrectly and missed 86 corrosion frames. A second model using only the left margin achieved 68.1% balanced accuracy. This result raises the possibility that background, camera position or recording session explains part of the apparent discrimination.')
note(686,'Interpretation','The result supports a limited classroom comparison. Collect new sessions with matched framing and equipment, then evaluate previously unseen motors before making any reliability claim. A negative prediction cannot rule out damage.')
c.showPage()

page(6,'05   /   Verification','Software checks and laboratory plan')
head(185,'Automated engine checks')
para(208,'The five test groups below passed locally. Run python -m unittest test_engine -v from the project directory to repeat the checks.')
table(254,[
    ['Test group','Verified result'],
    ['Simulated frames','Normal and Critical at four times, valid JPEG preview'],
    ['Thresholds','69.9, 70 and 90 °C give Normal, Warning and Critical'],
    ['Local peak','One 50 °C cell in an 8 x 8 grid at 30 °C triggers Warning'],
    ['Visual input','Bright pixels yield Review and no Celsius readings'],
    ['Validation','Invalid shapes and non-finite grids raise input errors']
],[56,204],29)
head(465,'Pending laboratory validation')
for i,(title,body) in enumerate([
    ('01    Measurement','Compare calibrated readings with an independent reference over the intended range. Report mean absolute error in °C.'),
    ('02    Acquisition','Record camera position, ambient temperature, emissivity, motor ID and load. Keep each run in a single split.'),
    ('03    Diagnosis','Ask the laboratory supervisor to verify labels independently. Reserve unseen motors and sessions for the final test.')]):
    y=496+i*59
    line(45,y,title,12,bold,accent)
    para(y,body,202,345,11.6,15)
note(686,'Operational checks','Replay labelled runs. Measure missed events, false alerts per hour and time from event onset to notification. Disconnect the source and check for stale data. Confirm acknowledgement and compare exports against the recorded readings.')
c.showPage()

page(7,'06   /   Discussion','Demonstration and viva questions')
head(181,'Demonstration sequence')
para(204,'Start a normal simulation and observe the trend. Switch to localized heating, inspect the marked region and acknowledge the alert. Open the two public images. Explain why their model scores and the synthetic Celsius peaks represent different quantities. Export the inspection PDF and the history CSV.')
for i,(q,a) in enumerate([
    ('Why use a linear classifier?','Forty intensity features allow a small, reproducible baseline. A larger network would still need independent motors and control of scene differences.'),
    ('Why does a normal reading fail to prove motor health?','The rule evaluates surface pixels visible at one instant. A hidden fault, weak thermal signature or incorrect framing may leave every value below the thresholds.'),
    ('How could the system improve localization?','Register each camera view to labelled motor regions. Exclude overlays and background, require a sustained cluster of hot pixels and test against annotated regions.'),
    ('What would justify predictive maintenance claims?','Follow motors through time with verified inspection outcomes. Test whether warnings precede faults on separate machines and quantify the useful lead time.')]):
    y=305+i*80
    line(45,y,q,13.4,bold,accent)
    para(y+20,a,size=11.8,step=15)
head(638,'References and reproducibility')
para(661,'[1] Kulkarni, V. V., Kundu, M. and Simha, J. B. (2026). Induction Motor-Thermal Images. Mendeley Data, version 2. Creative Commons Attribution 4.0.',size=11.4,step=15)
for x,caption,url in [(45,'doi.org/10.17632/pymtdhfzbj.2','https://doi.org/10.17632/pymtdhfzbj.2'),(275,'creativecommons.org/licenses/by/4.0/','https://creativecommons.org/licenses/by/4.0/')]:
    line(x,697,caption,11.3,bold,accent)
    c.linkURL(url,(x,H-701,x+205,H-685),relative=0)
para(727,'Project evidence: ml/train.py reproduces the classifier. The files ml/metrics.json and ml/predictions.csv record fold results and frame-level predictions. The calculation rules and boundary tests are in engine.py and test_engine.py.',size=11.5,step=15)
c.showPage()
page(8,'Appendix   /   Real sensor data','Where is the hottest point?')
para(176,'Two FLIR C5 study images [1] include small radiometric frames alongside their display images. The optional FLIR upload mode uses flyr 5.1.0 to convert the embedded sensor data into 160 × 120 Celsius grids.')
import numpy as np
for i,label in enumerate(['healthy','corroded']):
    grid=np.loadtxt(root/'samples'/('flir_'+label+'.csv'),delimiter=',')
    r=analyze(grid,dict(warning=70,critical=90,rise=20))
    image(io.BytesIO(base64.b64decode(r['image'].split(',')[1])),45+258*i,238,247,185)
    line(45+258*i,446,label.capitalize()+' bearing sample',12,bold)
table(467,[['Frame','Display spot','Grid spot','Scene peak','Alert'],
           ['HML 0730','38.0 °C','38.035 °C','73.20 °C','Warning'],
           ['CML 0510','38.6 °C','38.494 °C','99.35 °C','Critical']],[53,145,247,345,451])
para(586,'The marked camera spots map approximately to pixels (114, 54) and (113, 50). Converted values differ from the displayed spots by less than 0.11 °C. This comparison uses the same sensor twice. It cannot establish absolute accuracy. Both files specify emissivity 0.95, distance 1 m and relative humidity 50%.')
note(686,'Why does the healthy sample trigger a warning?','The peak lies at the right edge of the scene in both images, outside the marked housing spot. A full-frame alert cannot identify the bearing as the heat source. Verify the component boundary before making that inference.')
c.showPage()
c.save()
