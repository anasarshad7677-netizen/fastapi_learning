from fastapi import FastAPI, Path, HTTPException, Query
import json
from fastapi.responses import JSONResponse
from typing import Annotated, Literal, Optional
from pydantic import BaseModel, Field, computed_field, field_validator

app = FastAPI()


class Patient(BaseModel):
    id: Annotated[str, Field(..., description='id of the patient', examples=['P001'])]
    name: Annotated[str, Field(..., description='Name of the patient')]
    city: Annotated[str, Field(..., description='Name of the city living')]
    age: Annotated[int, Field(..., gt=0, lt=100, description='age of the patient')]
    gender: Annotated[Literal['Male', 'Female', 'Other'], Field(..., description='gender of the patient')]
    height: Annotated[float, Field(..., gt=0, description='height of the patient')]
    weight: Annotated[float, Field(..., gt=0, description='weightn of the patient')]

    @field_validator('gender', mode='before')
    @classmethod
    def normalize_gender(cls, v):
        if isinstance(v, str):
            return v.strip().capitalize()
        return v

    @computed_field
    @property
    def bmi(self) -> float:
        bmi = round(self.weight / (self.height ** 2), 2)
        return bmi

    @computed_field
    @property
    def verdict(self) -> str:
        if self.bmi < 18.5:
            return 'underweight'
        elif self.bmi < 25:
            return 'normal'
        elif self.bmi < 30:
            return 'overweight'
        else:
            return 'obese'


class Patient_update(BaseModel):
    name: Annotated[Optional[str], Field(default=None)]
    city: Annotated[Optional[str], Field(default=None)]
    age: Annotated[Optional[int], Field(default=None, gt=0, lt=100)]
    gender: Annotated[Optional[Literal['Male', 'Female', 'Other']], Field(default=None)]
    height: Annotated[Optional[float], Field(default=None, gt=0)]
    weight: Annotated[Optional[float], Field(default=None, gt=0)]

    @field_validator('gender', mode='before')
    @classmethod
    def normalize_gender(cls, v):
        if isinstance(v, str):
            return v.strip().capitalize()
        return v


def load_data():
    with open('patients.json', 'r') as f:
        data = json.load(f)
    return data


def save_data(data):
    with open('patients.json', 'w') as f:
        json.dump(data, f, indent=4)


@app.get("/")
def hello():
    return {'message': 'Patient management system API'}


@app.get('/about')
def about():
    return {'message': 'A fully functional api for hostpital website'}


@app.get('/view')
def view():
    data = load_data()
    return data


@app.get('/patient/{patient_id}')
def view_patient(patient_id: str = Path(..., description='ID of the patient in the db', examples=['P001'])):
    data = load_data()
    patient_id_upper = patient_id.upper()
    if patient_id_upper in data:
        return data[patient_id_upper]
    raise HTTPException(status_code=404, detail='patient not found')


@app.get('/sort')
def sort_patients(
    sort_by: str = Query(..., description='sort on the basis of height, weight, bmi'),
    order: str = Query('asc', description='sort in asc or desc order')
):
    valid_fields = ['height', 'weight', 'bmi']
    sort_by = sort_by.lower()
    order = order.lower()

    if sort_by not in valid_fields:
        raise HTTPException(
            status_code=400,
            detail=f'Invalid field. Select from {valid_fields}'
        )

    if order not in ['asc', 'desc']:
        raise HTTPException(
            status_code=400,
            detail='Invalid order type. Select between asc and desc'
        )

    data = load_data()
    sort_order = True if order == 'desc' else False

    sorted_data = sorted(
        data.values(),
        key=lambda x: x.get(sort_by, 0),
        reverse=sort_order
    )

    return sorted_data


@app.post('/create')
def create_patient(patient: Patient):
    data = load_data()
    patient_id_upper = patient.id.upper()

    if patient_id_upper in data:
        raise HTTPException(status_code=400, detail='patient already exists')

    data[patient_id_upper] = patient.model_dump(exclude=['id'])
    save_data(data)
    return JSONResponse(status_code=201, content={'message': 'patient created successfully'})


@app.put('/edit/{patient_id}')
def update_patient(patient_id: str, patient_update: Patient_update):
    data = load_data()
    patient_id_upper = patient_id.upper()

    if patient_id_upper not in data:
        raise HTTPException(status_code=404, detail='patient not found')

    existing_patient_info = data[patient_id_upper]
    updated_patient_info = patient_update.model_dump(exclude_unset=True)

    for key, value in updated_patient_info.items():
        existing_patient_info[key] = value

    if 'gender' in existing_patient_info and isinstance(existing_patient_info['gender'], str):
        existing_patient_info['gender'] = existing_patient_info['gender'].strip().capitalize()

    existing_patient_info['id'] = patient_id_upper
    patient_pydantic_obj = Patient(**existing_patient_info)

    existing_patient_info = patient_pydantic_obj.model_dump(exclude={'id'})
    data[patient_id_upper] = existing_patient_info

    save_data(data)
    return JSONResponse(status_code=200, content={'message': 'patient updated'})

@app.delete('/delete/{patient_id}')
def delete_patient(patient_id:str):
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code = 404,detail='patient not found')

    del data[patient_id]

    save_data(data)

    return JSONResponse(status_code = 200,content = {'message':'patient successfully deleted from db'})