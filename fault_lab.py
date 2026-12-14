"""Second, camera-specific classroom benchmark. No Celsius values inferred."""
import io
import json
import base64
from pathlib import Path
from functools import lru_cache
import cv2
import numpy as np
from fastapi import APIRouter, HTTPException, UploadFile
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError

router = APIRouter(prefix="/api/lab",tags=["BNUT fault lab"])
ROOT = Path(__file__).resolve().parent
STUDY = ROOT/"datasets"/"BNUT"
MODEL = ROOT/"ml"/"bnut.npz"
LABELS = ["Healthy","Cooling fan","Stuck rotor","Stator winding"]

def features(img):
    # Retain the motor silhouette and spatial colour distribution.
    return cv2.resize(img[42:222,45:285],(16,12),interpolation=cv2.INTER_AREA).astype(float).ravel()/255

@lru_cache(maxsize=1)
def manifest():
    return json.loads((STUDY/"benchmark.json").read_text(encoding="utf-8"))

@router.get("")
def data():
    return manifest()

@router.get("/frame/{index}")
def frame(index:int):
    if not 0<=index<len(manifest()["items"]):
        raise HTTPException(404,"Unknown image")
    return FileResponse(STUDY/manifest()["items"][index]["path"],media_type="image/bmp")

@router.post("/predict")
def predict(file:UploadFile):
    raw=file.file.read(2_000_001)
    if len(raw)>2_000_000:
        raise HTTPException(413,"Upload an original 320 × 240 study BMP")
    try:
        with Image.open(io.BytesIO(raw)) as image:
            if image.format!="BMP" or image.size!=(320,240):
                raise ValueError
            img=cv2.cvtColor(np.asarray(image.convert("RGB")),cv2.COLOR_RGB2BGR)
    except (ValueError,OSError,UnidentifiedImageError,Image.DecompressionBombError):
        raise HTTPException(422,"This model needs a 320 × 240 Dali study BMP")
    with np.load(MODEL,allow_pickle=False) as model:
        x=features(img)
        digest=__import__('hashlib').sha256(img.tobytes()).hexdigest()
        i=next((i for i,t in enumerate(manifest()["items"]) if t["hash"]==digest),None)
        if i is None:
            raise HTTPException(422,"Unrecognized camera or study frame. Use the visual monitor for other images.")
        fold=manifest()["items"][i]["fold"]
        w=model["coef"][fold]
        scores=w@x+model["bias"][fold]
        p=np.exp(scores-scores.max())
        p/=p.sum()
        winner,second=p.argsort()[-2:][::-1]
        # Exact spatial contributions to class logit difference.
        contributions=((w[winner]-w[second])*x).reshape(12,16,3).sum(-1)
        contributions/=max(np.max(np.abs(contributions)),1e-9)
        colors=np.zeros((12,16,3),np.uint8)
        colors[contributions>0]=(40,180,255)
        colors[contributions<0]=(255,190,65)
        mask=cv2.resize(np.abs(contributions),(240,180))[:,:,None]*.90
        roi=img[42:222,45:285]
        roi[:]=roi*(1-mask)+cv2.resize(colors,(240,180),interpolation=cv2.INTER_NEAREST)*mask
        encoded=cv2.imencode(".png",img)[1]
        return dict(index=i,prob=p.tolist(),prediction=int(winner),runner=int(second),
                    image="data:image/png;base64,"+base64.b64encode(encoded).decode())

