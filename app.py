import json
import os
from typing import Annotated, Literal

from fastapi import FastAPI
from pydantic import BaseModel, ConfigDict, Field

import llm
from model import model

app = FastAPI(title='Flight POST Lab: Delhi → Cochin')
Airline = Literal['IndiGo', 'Air India']
Stops = Annotated[int, Field(strict=True, ge=0, le=1)]


class Input(BaseModel):
    model_config = ConfigDict(extra='forbid')


class Flight(Input):
    airline: Airline
    stops: Stops


@app.post('/predict')
def predict(flight: Flight):
    price, n = model[flight.airline, flight.stops]
    trip = 'บินตรง' if flight.stops == 0 else 'ต่อเครื่อง 1 ครั้ง'
    return {
        'predicted_price': price, 'unit': 'dataset_price_unit', 'training_examples': n,
        'message': f'Delhi ไป Cochin กับ {flight.airline} แบบ{trip} ประเมินได้ {price:,.1f} หน่วยราคาตามชุดข้อมูล '
                   f'จากค่ากลางของเที่ยวบินลักษณะเดียวกัน {n} รายการในปี 2019 ไม่ใช่ราคาจองวันนี้',
    }


class State(Input):
    airline: Airline | None = None
    stops: Stops | None = None


class Turn(Input):
    message: str = Field(default='', max_length=200)
    state: State = Field(default_factory=State)


def use_llm() -> bool:
    return llm.available() and os.getenv('USE_LLM', '1') != '0'

def read_with_llm(text: str, state: State) -> State:
    # LLM แค่แกะข้อความอิสระเป็นช่อง ห้ามเดา ช่องที่ไม่ได้พูดถึงต้องเป็น null
    system = (
        'Extract flight details from the Thai or English message. Keys: airline (exactly "IndiGo" or "Air India"), '
        'stops (integer 0 for nonstop/บินตรง, 1 for one stop/ต่อเครื่อง 1 ครั้ง). '
        'Use null for anything not explicitly said. Never guess. Return a JSON object only.'
    )
    try:
        data = llm.chat_json([{'role': 'system', 'content': system}, {'role': 'user', 'content': text}])
    except llm.LLMError:
        return state
    airline = data.get('airline') if data.get('airline') in ('IndiGo', 'Air India') else None
    stops = data.get('stops') if data.get('stops') in (0, 1) and not isinstance(data.get('stops'), bool) else None
    return State(airline=state.airline or airline, stops=state.stops if state.stops is not None else stops)

def explain(result: dict) -> str | None:
    # LLM เรียบเรียงผลให้เป็นภาษาคน ตัวเลขทั้งหมดมาจาก /predict
    try:
        return llm.chat([
            {'role': 'system', 'content': (
                'คุณช่วยอธิบายราคาตั๋วเครื่องบินให้ผู้โดยสารเข้าใจง่าย ตอบภาษาไทย 3-4 ประโยค '
                'ใช้เฉพาะตัวเลขใน JSON ห้ามเดาเพิ่ม บอกว่าเป็นค่าประมาณจากข้อมูลปี 2019 ไม่ใช่ราคาจองวันนี้ '
                'และแนะนำสิ่งที่ลองเปลี่ยนเพื่อเปรียบเทียบ 1 อย่าง')},
            {'role': 'user', 'content': json.dumps(result, ensure_ascii=False)},
        ], max_tokens=400)
    except llm.LLMError:
        return None

@app.post('/chat')
def chat(turn: Turn):
    # โหมดมาตรฐาน: อ่านเฉพาะคำตอบของคำถามปัจจุบัน ไม่ต้องใช้ LLM
    # ถ้ามี LLM_API_KEY: อ่านประโยคอิสระได้ และเพิ่มคำอธิบายผลใน explanation
    state = turn.state.model_copy()
    text = turn.message.strip().casefold()
    if use_llm() and text:
        state = read_with_llm(turn.message, state)
    elif state.airline is None:
        state.airline = {'indigo': 'IndiGo', 'air india': 'Air India'}.get(text)
    elif state.stops is None:
        state.stops = {'0': 0, 'บินตรง': 0, '1': 1, 'ต่อเครื่อง 1 ครั้ง': 1}.get(text)
    if state.airline is None:
        return {'status': 'need_input', 'state': state, 'message': 'Delhi ไป Cochin ต้องการบินกับ IndiGo หรือ Air India?'}
    if state.stops is None:
        return {'status': 'need_input', 'state': state, 'message': 'ต้องการบินตรง (0) หรือต่อเครื่อง 1 ครั้ง (1)?'}
    result = predict(Flight(**state.model_dump()))
    answer = {'status': 'complete', 'state': state, **result}
    if use_llm():
        answer['explanation'] = explain(result)
    return answer
