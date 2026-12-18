import json
import os
import re
from contextlib import asynccontextmanager
from typing import Annotated, Literal

from fastapi import FastAPI, HTTPException, Request
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, ValidationError

import llm
from model import train_model


Source = Literal["Banglore", "Chennai", "Delhi", "Kolkata", "Mumbai"]
Destination = Literal["Banglore", "Cochin", "Delhi", "Hyderabad", "Kolkata", "New Delhi"]
Airline = Literal[
    "Air Asia", "Air India", "GoAir", "IndiGo", "Jet Airways", "Jet Airways Business",
    "Multiple carriers", "Multiple carriers Premium economy", "SpiceJet", "Trujet",
    "Vistara", "Vistara Premium economy",
]
Stops = Annotated[int, Field(strict=True, ge=0, le=4)]
Duration = Annotated[int, Field(strict=True, ge=75, le=2860)]

ROUTES = {
    "Banglore": ("Delhi", "New Delhi"),
    "Chennai": ("Kolkata",),
    "Delhi": ("Cochin",),
    "Kolkata": ("Banglore",),
    "Mumbai": ("Hyderabad",),
}
QUESTIONS = {
    "source": "ออกจากเมืองไหน? เลือก Banglore, Chennai, Delhi, Kolkata หรือ Mumbai",
    "destination": "ปลายทางที่ต้องการคือเมืองไหน?",
    "airline": "เดินทางกับสายการบินอะไร? เช่น IndiGo หรือ Air India",
    "stops": "แวะกี่จุด? ตอบ 0–4 โดย 0 หมายถึงบินตรง",
    "duration_minutes": "ใช้เวลาเดินทางรวมกี่นาที? เช่น 2 ชั่วโมง = 120 นาที",
}
NOTICE = "ราคาประมาณจากข้อมูลเที่ยวบินอินเดียปี 2019 สำหรับฝึกในห้องเรียน ไม่ใช่ราคาปัจจุบัน"
EXAMPLE = {
    "source": "Delhi",
    "destination": "Cochin",
    "airline": "IndiGo",
    "stops": 0,
    "duration_minutes": 190,
}


class FlightInput(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"example": EXAMPLE})

    source: Source
    destination: Destination
    airline: Airline
    stops: Stops
    duration_minutes: Duration


class FlightDraft(BaseModel):
    model_config = ConfigDict(extra="forbid")

    source: Source | None = None
    destination: Destination | None = None
    airline: Airline | None = None
    stops: Stops | None = None
    duration_minutes: Duration | None = None


class ChatInput(BaseModel):
    model_config = ConfigDict(extra="forbid", json_schema_extra={"example": {"answers": {}}})

    answers: FlightDraft = Field(default_factory=FlightDraft)
    message: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)] | None = None


class Prediction(BaseModel):
    estimated_price: int
    currency: Literal["INR"] = "INR"
    inputs: FlightInput
    note: str = NOTICE


class NeedInput(BaseModel):
    status: Literal["need_input"] = "need_input"
    answers: FlightDraft
    missing_fields: list[str]
    reply: str


class ChatPrediction(BaseModel):
    status: Literal["predicted"] = "predicted"
    prediction: Prediction
    reply: str
    next_step: str
    explanation: str | None = None


@asynccontextmanager
async def lifespan(app: FastAPI):
    app.state.model = train_model()
    yield


app = FastAPI(title="Flight Price POST Lab", lifespan=lifespan)


def validate_route(source: Source | None, destination: Destination | None):
    if source is not None and destination is not None and destination not in ROUTES[source]:
        options = ", ".join(ROUTES[source])
        raise HTTPException(422, f"ไม่มีเส้นทาง {source} → {destination} ในชุดสอน จาก {source} เลือก {options}")


def predict_price(flight: FlightInput, request: Request) -> Prediction:
    validate_route(flight.source, flight.destination)
    price = request.app.state.model.predict([flight.model_dump()])[0]
    return Prediction(estimated_price=round(float(price)), inputs=flight)


@app.post("/predict", response_model=Prediction)
def predict(flight: FlightInput, request: Request):
    return predict_price(flight, request)


def extract_with_llm(message: str, answers: dict) -> dict:
    # The language model only fills fields. It cannot set the estimate or change supplied answers.
    system = (
        "Extract explicitly provided flight details from the user's message, in Thai or English. "
        "Use known answers only as context. Never guess, infer from a route, or invent values. "
        "Set EVERY absent, unsupported, or ambiguous field to null, including absent numbers. "
        "Example: 'Delhi to Cochin with IndiGo' has null stops and null duration_minutes. "
        "Convert duration to minutes; a nonstop flight means zero stops. "
        "The dataset spells Bangalore as Banglore. Delhi and New Delhi are separate dataset labels. "
        "Return a JSON object with keys: source, destination, airline, stops, duration_minutes. JSON only."
    )
    try:
        data = llm.chat_json([
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps({"known_answers": answers, "message": message}, ensure_ascii=False)},
        ])
        extracted = FlightDraft.model_validate(data).model_dump(exclude_none=True)
    except (llm.LLMError, ValidationError) as error:
        raise HTTPException(502, "อ่านคำตอบจาก LLM ไม่ได้ ลองใช้ answers แบบ JSON หรือปิด LLM (ลบ LLM_API_KEY)") from error
    # Guard against the language model inventing a number or choosing a city that was not mentioned.
    text = message.casefold()
    next_field = next(field for field in QUESTIONS if field not in answers)
    isolated_number = message.isdecimal()
    if re.match(r"^บินตรง(?:[,.\s]*(?:ใช้เวลา|$))", text):
        extracted["stops"] = 0
    mentions = {
        "stops": re.search(r"บินตรง|แวะ|ต่อเครื่อง|\b(?:stops?|non[- ]?stop|direct|layovers?)\b", text),
        "duration_minutes": re.search(r"ชั่วโมง|นาที|\b(?:hours?|hrs?|minutes?|mins?)\b", text),
    }
    for field in ("source", "destination", "airline"):
        if field in extracted:
            label = extracted[field].casefold()
            label = r"(?:banglore|bangalore)" if label == "banglore" else re.escape(label)
            mentions[field] = re.search(rf"(?<![a-z]){label}(?![a-z])", text)
    return {
        field: value
        for field, value in extracted.items()
        if field not in answers and (mentions.get(field) or (field == next_field and isolated_number))
    }


def explain(prediction: Prediction) -> str | None:
    # LLM เรียบเรียงผลเป็นภาษาคน แต่ตัวเลขทั้งหมดมาจากโมเดลราคา ไม่ใช่จาก LLM
    facts = prediction.model_dump()
    try:
        return llm.chat([
            {"role": "system", "content": (
                "คุณเป็นผู้ช่วยอธิบายราคาตั๋วเครื่องบินให้ผู้โดยสารเข้าใจง่าย ตอบภาษาไทย 3-4 ประโยค "
                "ใช้เฉพาะตัวเลขและข้อเท็จจริงใน JSON ที่ให้ ห้ามเดาตัวเลขเพิ่ม ระบุหน่วย INR "
                "และบอกว่าเป็นค่าประมาณจากข้อมูลปี 2019 ไม่ใช่ราคาจองวันนี้ พร้อมแนะนำให้ลองเปลี่ยนเพียง 1 ช่องจาก airline, stops หรือ duration_minutes เพื่อเทียบ ห้ามพูดถึงวันเดินทาง ฤดูกาล หรือปัจจัยอื่นที่โมเดลไม่ได้รับ")},
            {"role": "user", "content": json.dumps(facts, ensure_ascii=False)},
        ], max_tokens=400)
    except llm.LLMError:
        return None

@app.post("/chat", response_model=NeedInput | ChatPrediction)
def chat(turn: ChatInput, request: Request):
    answers = turn.answers.model_dump(exclude_none=True)
    validate_route(turn.answers.source, turn.answers.destination)
    missing = [field for field in QUESTIONS if field not in answers]

    if turn.message is not None and missing:
        if llm.available() and os.getenv("USE_LLM", "1") != "0":
            answers.update(extract_with_llm(turn.message, answers))
        else:
            field = missing[0]
            value = turn.message
            if field in ("stops", "duration_minutes") and value.isdecimal():
                value = int(value)
            try:
                parsed = FlightDraft.model_validate({field: value})
            except ValidationError as error:
                raise HTTPException(422, f"คำตอบไม่ตรงกับช่อง {field}: {QUESTIONS[field]}") from error
            answers.update(parsed.model_dump(exclude_none=True))

    validate_route(answers.get("source"), answers.get("destination"))
    missing = [field for field in QUESTIONS if field not in answers]
    if missing:
        next_field = missing[0]
        question = QUESTIONS[next_field]
        if next_field == "destination":
            question += " เลือก " + " หรือ ".join(ROUTES[answers["source"]])
        return NeedInput(answers=FlightDraft.model_validate(answers), missing_fields=missing, reply=question)

    flight = FlightInput.model_validate(answers)
    prediction = predict_price(flight, request)
    return ChatPrediction(
        explanation=explain(prediction) if llm.available() and os.getenv("USE_LLM", "1") != "0" else None,
        prediction=prediction,
        reply=(f"ประเมิน {prediction.estimated_price:,} INR สำหรับ {flight.source} → {flight.destination} "
               f"กับ {flight.airline} แวะ {flight.stops} จุด ใช้เวลา {flight.duration_minutes} นาที "
               f"{prediction.note}"),
        next_step="ลองเปลี่ยนสายการบินหรือเวลาเดินทางทีละค่า แล้วเทียบผลประมาณจากโมเดล",
    )
