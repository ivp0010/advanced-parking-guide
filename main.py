import os
import shutil
from pathlib import Path
from uuid import uuid4
from typing import Annotated
from fastapi import FastAPI, Depends, File, HTTPException, UploadFile
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field 
from sqlalchemy import create_engine, text, Column, Integer, String 
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import Session

app = FastAPI()
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True) 
Base = declarative_base()
images_dir = Path(__file__).resolve().parent
images_dir.mkdir(exist_ok=True)

class ImageRecord(Base):
    __tablename__ = "images"

    id = Column(Integer, primary_key=True)
    path = Column(String, nullable=False)
    content_type = Column(String, nullable=False)

class CameraCommand(Base):
    __tablename__ = "camera"
    id = Column(Integer, primary_key=True)
    interval_seconds = Column(Integer, nullable=False, default=60)




Base.metadata.create_all(engine)


class Message(BaseModel):
    message: str = Field(min_length=1)

def get_db():
    with Session(engine) as db:
        yield db 


#allows camera to send pictures to database
@app.post("/images")
async def upload_image(file: UploadFile = File(...), db: Session = Depends(get_db)):
    if file.content_type not in {"image/png", "image/jpeg", "image/webp"}:
        raise HTTPException(415, "Upload a PNG, JPEG, or WebP image")

    path = images_dir / uuid4().hex
    with path.open("wb") as output:
        shutil.copyfileobj(file.file, output)

    image = ImageRecord(path=str(path), content_type=file.content_type)
    db.add(image)
    db.commit()
    db.refresh(image)

    return {"id": image.id, "url": f"/images/{image.id}"}

#allows app to get images 
@app.get("/images/{image_id}")
async def get_image(image_id: int, db: Session = Depends(get_db)):
    image = db.query(ImageRecord).filter(ImageRecord.id == image_id).first()

    if image is None:
        raise HTTPException(status_code=404, detail="Image not found")

    path = Path(image.path)
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Image file missing on server")

    return FileResponse(path, media_type=image.content_type)

#sets interval for camera to be containarized on cloud server
def save_interval(interval: int, camera_id: int):
    
    if interval <= 0:
        raise ValueError("Intefval must be positive")
    
    with Session(engine) as db:
        camera = db.query(CameraCommand).filter_by(id=camera_id).first()

        if camera is None:
            camera = CameraCommand(id=camera_id, interval_seconds=interval)
        else:
            camera.interval_seconds = interval

        db.commit()
               

#info that goes to camera 
@app.get("/camera_cmd/get_info/{camera_id}")
async def get_camera_cmd(camera_id: int, db: Session = Depends(get_db)):
    camera = db.query(CameraCommand).filter(CameraCommand.id == camera_id).first()

    if camera is None:
        raise HTTPException(status_code=404, detail="Camera not found")

    return {
            "camera_id": camera.id,
            "interval_seconds": camera.interval_seconds,
    }




#testing 

@app.get("/db-check")
async def db_check(db: Annotated[Session, Depends(get_db)]):
        result = db.execute(text("SELECT 1")).scalar_one()
        return {"connected": result == 1}


@app.get("/")
async def home():
    return {"Server Status": "Online"}

@app.get("/place")
async def place():
    return {"hello": "world"}

@app.get("/ping")
async def ping():
    return {"ping": "pong"}



