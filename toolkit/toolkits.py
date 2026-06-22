import pandas as pd
from typing import Literal
from langchain_core.tools import tool

@tool
def check_availability_by_doctor(desired_date: str, doctor_name: Literal['kevin anderson','robert martinez','susan davis','daniel miller','sarah wilson','michael green','lisa brown','jane smith','emily johnson','john doe']):
    """
    Checking the database if we have availability for the specific doctor.
    desired_date: The date to check in format 'DD-MM-YYYY' (e.g. '07-08-2024').
    doctor_name: The name of the doctor.
    """
    df = pd.read_csv(r"doctor_availability.csv")
    df['date_slot_time'] = df['date_slot'].apply(lambda input: input.split(' ')[-1])
    
    rows = list(df[(df['date_slot'].apply(lambda input: input.split(' ')[0]) == desired_date)&(df['doctor_name'] == doctor_name)&(df['is_available'] == True)]['date_slot_time'])

    if len(rows) == 0:
        output = "No availability in the entire day"
    else:
        output = f'This availability for {desired_date}\n'
        output += "Available slots: " + ', '.join(rows)

    return output

@tool
def check_availability_by_specialization(desired_date: str, specialization: Literal["general_dentist", "cosmetic_dentist", "prosthodontist", "pediatric_dentist","emergency_dentist","oral_surgeon","orthodontist"]):
    """
    Checking the database if we have availability for the specific specialization.
    desired_date: The date to check in format 'DD-MM-YYYY' (e.g. '07-08-2024').
    specialization: The specialization area.
    """
    df = pd.read_csv(r"doctor_availability.csv")
    df['date_slot_time'] = df['date_slot'].apply(lambda input: input.split(' ')[-1])
    rows = df[(df['date_slot'].apply(lambda input: input.split(' ')[0]) == desired_date) & (df['specialization'] == specialization) & (df['is_available'] == True)].groupby(['specialization', 'doctor_name'])['date_slot_time'].apply(list).reset_index(name='available_slots')

    if len(rows) == 0:
        output = "No availability in the entire day"
    else:
        def convert_to_am_pm(time_str):
            time_str = str(time_str)
            hours, minutes = map(int, time_str.split(":"))
            period = "AM" if hours < 12 else "PM"
            hours = hours % 12 or 12
            return f"{hours}:{minutes:02d} {period}"
        output = f'This availability for {desired_date}\n'
        for row in rows.values:
            output += row[1] + ". Available slots: \n" + ', \n'.join([convert_to_am_pm(value) for value in row[2]])+'\n'

    return output

@tool
def set_appointment(desired_date: str, id_number: int, doctor_name: Literal['kevin anderson','robert martinez','susan davis','daniel miller','sarah wilson','michael green','lisa brown','jane smith','emily johnson','john doe']):
    """
    Set appointment or slot with the doctor.
    desired_date: The date and time for the appointment in format 'DD-MM-YYYY HH:MM' (e.g. '07-08-2024 11:30').
    id_number: 7 or 8-digit identification number of the patient.
    doctor_name: The name of the doctor.
    """
    df = pd.read_csv(r"doctor_availability.csv")
   
    from datetime import datetime
    def convert_datetime_format(dt_str):
        dt = datetime.strptime(dt_str, "%d-%m-%Y %H:%M")
        return dt.strftime("%d-%m-%Y %H:%M")
    
    case = df[(df['date_slot'] == convert_datetime_format(desired_date))&(df['doctor_name'] == doctor_name)&(df['is_available'] == True)]
    if len(case) == 0:
        return "No available appointments for that particular case"
    else:
        df.loc[(df['date_slot'] == convert_datetime_format(desired_date))&(df['doctor_name'] == doctor_name) & (df['is_available'] == True), ['is_available','patient_to_attend']] = [False, id_number]
        df.to_csv('doctor_availability.csv', index = False)
        return "Successfully done"

@tool
def cancel_appointment(date: str, id_number: int, doctor_name: Literal['kevin anderson','robert martinez','susan davis','daniel miller','sarah wilson','michael green','lisa brown','jane smith','emily johnson','john doe']):
    """
    Canceling an appointment.
    date: The date and time of the appointment to cancel in format 'DD-MM-YYYY HH:MM' (e.g. '07-08-2024 11:30').
    id_number: 7 or 8-digit identification number of the patient.
    doctor_name: The name of the doctor.
    """
    df = pd.read_csv(r"doctor_availability.csv")
    case_to_remove = df[(df['date_slot'] == date)&(df['patient_to_attend'] == id_number)&(df['doctor_name'] == doctor_name)]
    if len(case_to_remove) == 0:
        return "You don´t have any appointment with that specifications"
    else:
        df.loc[(df['date_slot'] == date) & (df['patient_to_attend'] == id_number) & (df['doctor_name'] == doctor_name), ['is_available', 'patient_to_attend']] = [True, None]
        df.to_csv('doctor_availability.csv', index = False)
        return "Successfully cancelled"

@tool
def reschedule_appointment(old_date: str, new_date: str, id_number: int, doctor_name: Literal['kevin anderson','robert martinez','susan davis','daniel miller','sarah wilson','michael green','lisa brown','jane smith','emily johnson','john doe']):
    """
    Rescheduling an appointment.
    old_date: The date and time of the current appointment in format 'DD-MM-YYYY HH:MM' (e.g. '07-08-2024 11:30').
    new_date: The new date and time for the appointment in format 'DD-MM-YYYY HH:MM' (e.g. '08-08-2024 10:00').
    id_number: 7 or 8-digit identification number of the patient.
    doctor_name: The name of the doctor.
    """
    df = pd.read_csv(r"doctor_availability.csv")
    available_for_desired_date = df[(df['date_slot'] == new_date)&(df['is_available'] == True)&(df['doctor_name'] == doctor_name)]
    if len(available_for_desired_date) == 0:
        return "Not available slots in the desired period"
    else:
        cancel_appointment.invoke({'date': old_date, 'id_number': id_number, 'doctor_name': doctor_name})
        set_appointment.invoke({'desired_date': new_date, 'id_number': id_number, 'doctor_name': doctor_name})
        return "Successfully rescheduled for the desired time"
