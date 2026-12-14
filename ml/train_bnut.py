"""Four blocked folds with neighbouring frames removed. python -m ml.train_bnut"""
import hashlib,json
import numpy as np
import cv2
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix,balanced_accuracy_score,accuracy_score,f1_score
from fault_lab import STUDY,LABELS,MODEL,features

def metrics(y,p):
    return dict(accuracy=accuracy_score(y,p),balanced=balanced_accuracy_score(y,p),
                macro_f1=f1_score(y,p,average="macro"),confusion=confusion_matrix(y,p).tolist())

def main():
    items,x=[],[]
    for d in sorted((STUDY/"IR-Motor-bmp").iterdir()):
        if not d.is_dir():continue
        label={"Noload":0,"Fan":1,"Rotor-0":2}.get(d.name,3)
        paths=sorted(d.glob("*.bmp"),key=lambda p:int("".join(filter(str.isdigit,p.stem))))
        for j,path in enumerate(paths):
            img=cv2.imread(str(path))
            assert img.shape==(240,320,3)
            items.append(dict(path=path.relative_to(STUDY).as_posix(),group=d.name,label=label,
                        fold=j*4//len(paths),hash=hashlib.sha256(img.tobytes()).hexdigest()))
            x.append(features(img))
    assert len(items)==369
    x=np.array(x)
    y=np.array([i['label'] for i in items])
    predictions=np.full(y.shape,-1)
    coef,bias,records=[],[],[]
    for fold in range(4):
        test=np.array([item["fold"]==fold for item in items])
        hashes={items[i]["hash"] for i in np.flatnonzero(test)}
        train=np.array([item["hash"] not in hashes for item in items])
        for i in np.flatnonzero(test):
            for j in range(max(0,i-2),min(len(items),i+3)):
                if items[j]["group"]==items[i]["group"]:train[j]=False
        assert not any(test & train)
        model=LogisticRegression(class_weight="balanced",max_iter=2000,C=.25).fit(x[train],y[train])
        predictions[test]=model.predict(x[test])
        coef.append(model.coef_)
        bias.append(model.intercept_)
        records.append(dict(fold=fold,train=int(train.sum()),test=int(test.sum()),**metrics(y[test],predictions[test])))
    assert min(predictions)>=0
    for item,p in zip(items,predictions):item["predicted"]=int(p)
    np.savez_compressed(MODEL,coef=np.array(coef),bias=np.array(bias))
    results=dict(labels=LABELS,counts=np.bincount(y).tolist(),folds=records,**metrics(y,predictions),
                 majority=metrics(y,np.full_like(y,3)),unique=len({i["hash"] for i in items}))
    print(results)
    (STUDY/"benchmark.json").write_text(json.dumps(dict(**results,items=items),indent=2),encoding="utf8")
if __name__=="__main__": main()

