from pathlib import Path
import csv, json, shutil
base=Path('datasets')
out=Path('web-demo')
frames=out/'frames'
frames.mkdir(exist_ok=True)
rows=list(csv.DictReader((base/'index.csv').open(encoding='utf-8-sig')))
catalog={}
for code in ('HNL','HML','HFL','CNL','CML','CFL'):
    group=[row for row in rows if row['group']==code]
    indexes=set(range(0,len(group),max(1,len(group)//10)))|{len(group)-1}
    indexes.update(i for i,row in enumerate(group) if row['id'] in ('FLIR0672','FLIR0510','FLIR0730'))
    chosen=[group[i] for i in sorted(indexes)]
    catalog[code]={'label':group[0]['condition']+' · '+group[0]['load'],'frames':[{'id':row['id'],'peak':float(row['peak'])} for row in chosen]}
    for row in chosen:
        for key in ('image','csv'):
            shutil.copyfile(base/row[key],frames/Path(row[key]).name)
(out/'catalog.json').write_text(json.dumps(catalog),encoding='utf8')
