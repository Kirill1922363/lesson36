from fastapi import FastAPI, Depends, HTTPException, status
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr, field_validator
import re
from typing import List

from database import get_db, create_tables
from models import Participant

app = FastAPI(title="Events Participants API")

create_tables()


class ParticipantCreate(BaseModel):
    name: str
    email: EmailStr
    event: str
    age: int

    @field_validator('name')
    @classmethod
    def name_must_not_contain_digits(cls, v):
        if any(char.isdigit() for char in v):
            raise ValueError('Ім\'я не повинно містити цифр')
        return v.strip()

    @field_validator('age')
    @classmethod
    def age_must_be_valid(cls, v):
        if v < 12 or v > 120:
            raise ValueError('Вік повинен бути від 12 до 120 років')
        return v


class ParticipantResponse(BaseModel):
    id: int
    name: str
    email: str
    event: str
    age: int

    model_config = {"from_attributes": True} 


@app.post("/participants/", response_model=ParticipantResponse, status_code=status.HTTP_201_CREATED)
def create_participant(participant: ParticipantCreate, db: Session = Depends(get_db)):
    """Створює нового учасника"""
    

    existing_participant = db.query(Participant).filter(
        Participant.email == participant.email
    ).first()
    
    if existing_participant:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail="Учасник з таким email вже існує"
        )
    

    db_participant = Participant(
        name=participant.name,
        email=participant.email,
        event=participant.event,
        age=participant.age
    )
    
    db.add(db_participant)
    db.commit()
    db.refresh(db_participant)
    
    return db_participant


@app.get("/participants/event/{event_name}", response_model=List[ParticipantResponse])
def get_participants_by_event(event_name: str, db: Session = Depends(get_db)):
    """Повертає учасників конкретної події"""
    participants = db.query(Participant).filter(
        Participant.event == event_name
    ).all()
    

    return participants


@app.get("/participants/", response_model=List[ParticipantResponse])
def get_all_participants(db: Session = Depends(get_db)):
    """Повертає всіх учасників"""
    return db.query(Participant).all()


@app.get("/")
def root():
    """Головна сторінка"""
    return {
        "message": "Events Participants API",
        "docs": "/docs"
    }


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(f"{__name__}:app", port=8000, reload=True)
