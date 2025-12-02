from fastapi import FastAPI,Path,HTTPException,Query
import json
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field, computed_field
from typing import Annotated,Literal,Optional


class Patient(BaseModel):
    id: Annotated[str,Field(...,description="Id of the patient", examples=['P001'])]
    name:Annotated[str,Field(...,description="Name of the patient")]
    age: Annotated[int,Field(...,description="Age of the patient",gt=0,lt=150)]
    weight: Annotated[int,Field(...,description="Weight of the patient in KGs",gt=0)]
    height:  Annotated[float,Field(...,description="Weight of the patient in Meters",gt=0)]
    city:Annotated[str,Field(...,description="City of the patient")]
    gender:Annotated[Literal['male','female','other'],Field(...,description="Gender of the patient")]
    @computed_field
    @property
    def bmi(self)->float:
        bmi=round(self.weight/(self.height**2),2)
        return bmi

    @computed_field
    @property
    def obese(self)->bool:
        if self.bmi>30:
            return True
        else:
            return False


class PatientsUpdateModel(BaseModel):
    name: Annotated[Optional[str] | None, Field(None,description="Name of the patient")]
    age: Annotated[Optional[int] | None, Field(None,description="Age of the patient", gt=0, lt=150)]
    weight: Annotated[Optional[int] | None, Field( None,description="Weight of the patient in KGs", gt=0)]
    height: Annotated[Optional[float] | None, Field( None,description="Weight of the patient in Meters", gt=0)]
    city: Annotated[Optional[str] | None, Field( None,description="City of the patient")]
    gender: Annotated[Optional[Literal['male', 'female', 'other']] | None, Field(None,description="Gender of the patient")]
    #
    # @model_validator(mode="after")
    # def validate_weight_height_pair(self):
    #     if (self.weight is None) ^ (self.height is None):
    #         raise ValueError("Weight and height must be updated together.")
    #     return self
    #
    # @computed_field
    # @property
    # def bmi(self) -> float | None:
    #     if self.weight is None or self.height is None:
    #         return None
    #     return round(self.weight / (self.height ** 2), 2)
    #
    # @computed_field
    # @property
    # def obese(self) -> bool | None:
    #     if self.bmi is None:
    #         return None
    #     return self.bmi > 30


app=FastAPI()

def load_data():
    with open ('patients.json') as f:
        data=json.load(f)
    return data


@app.get("/")
def hello():
    return {'msg':'Patient Management system'}

@app.get("/about")
def about():
    return {'msg':'An API for patient management system'}

@app.get("/view")
def view():
    data=load_data()
    return {'data':data}

@app.get("/patient/{patient_id}")
def view_patient(patient_id:str =Path(...,description="Patient ID in DB")):
    data=load_data()
    if patient_id in data:
        return {'data':data[patient_id]}
    raise HTTPException(status_code=404,detail="Patient ID not found")

@app.get("/sort")
def sort_patients(sort_by:str =Query(..., description="Sort patients by height weight or bmi"),order: str=Query('asc', description="sort in ascending(asc, default) or descending(desc) order")):
    valid_fields=['height','bmi','weight']
    if sort_by not in valid_fields:
        raise HTTPException(status_code=400,detail="invalid fields select from {}".format(valid_fields))
    if order not in ['asc','desc']:
        raise HTTPException(status_code=400,detail="invalid order select from {}".format(order))
    data=load_data()
    sorted_data=sorted(data.values(),key=lambda x:x.get(sort_by,0),reverse=order=='desc')
    return {'data':sorted_data}

def save_data(data):
    with open ('patients.json','w') as f:
        json.dump(data,f)


@app.post("/create_patient")
def create_patient(patient:Patient):
    # load Existing data
    data=load_data()

    # check if patient exists
    if patient.id in data:
        raise HTTPException(status_code=400,detail="Patient ID already exists")
    # add new patient
    data[patient.id]=patient.model_dump(exclude={'id'})
    #Save in the file
    save_data(data)
    from starlette.responses import JSONResponse
    return JSONResponse(status_code=200,content={'msg':'Patient created successfully'})


@app.put('/edit/{patient_id}')
def update_patient(patient_id: str, patient_update_model: PatientsUpdateModel):
    data = load_data()

    if patient_id not in data:
        raise HTTPException(status_code=404, detail="Patient ID not found")

    # Get current patient info
    patient_curr_info = data[patient_id]

    # Get only the fields that were actually provided in the request
    patient_updated_info = patient_update_model.model_dump(exclude_unset=True)

    # Update only the provided fields
    for key, value in patient_updated_info.items():
        patient_curr_info[key] = value

    # Add the ID back for validation
    patient_curr_info['id'] = patient_id

    # Now validate with ALL fields present (old + new)
    patient_pyd_obj = Patient(**patient_curr_info)

    # Store without the ID (as per your structure)
    data[patient_id] = patient_pyd_obj.model_dump(exclude={'id'})

    save_data(data)

    return JSONResponse(status_code=200, content={'msg': 'Patient info updated successfully'})


@app.delete('/delete/{patient_id}')
def delete_patient(patient_id: str):
    data = load_data()
    if patient_id not in data:
        raise HTTPException(status_code=404, detail="Patient ID not found")
    del data[patient_id]
    save_data(data)
    return JSONResponse(status_code=200, content={'msg': 'Patient deleted successfully'})