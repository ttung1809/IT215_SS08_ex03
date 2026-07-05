from fastapi import FastAPI, HTTPException, Query, Response, status
from pydantic import BaseModel, Field, field_validator
from typing import Optional
from datetime import date

app = FastAPI()

# ==========================
# Fake Database
# ==========================

desks = [
    {
        "id": 1,
        "desk_number": "DSK-A-01",
        "zone": "Zone A - Quiet Space",
        "price_per_day": 150000.0,
        "status": "AVAILABLE"
    },
    {
        "id": 2,
        "desk_number": "DSK-B-02",
        "zone": "Zone B - Creative",
        "price_per_day": 200000.0,
        "status": "AVAILABLE"
    },
    {
        "id": 3,
        "desk_number": "DSK-C-03",
        "zone": "Zone C - Panoramic",
        "price_per_day": 250000.0,
        "status": "MAINTENANCE"
    }
]

bookings = [
    {
        "id": 1,
        "desk_id": 1,
        "customer_name": "Nguyen Van A",
        "booking_date": "2026-07-01",
        "payment_status": "PAID"
    }
]

VALID_STATUS = {
    "AVAILABLE",
    "UNAVAILABLE",
    "MAINTENANCE"
}

VALID_PAYMENT = {
    "PENDING",
    "PAID",
    "CANCELLED"
}

# ==========================
# Pydantic Models
# ==========================

class DeskCreate(BaseModel):
    desk_number: str
    zone: str
    price_per_day: float = Field(gt=0)
    status: str

    @field_validator("status")
    @classmethod
    def validate_status(cls, value):
        if value not in VALID_STATUS:
            raise ValueError("Invalid status")
        return value


class BookingCreate(BaseModel):
    desk_id: int
    customer_name: str
    booking_date: date
    payment_status: str

    @field_validator("payment_status")
    @classmethod
    def validate_payment(cls, value):
        if value not in VALID_PAYMENT:
            raise ValueError("Invalid payment status")
        return value

# ==========================
# Helper
# ==========================

def find_desk(desk_id: int):
    for desk in desks:
        if desk["id"] == desk_id:
            return desk
    return None

# ==========================
# Desk APIs
# ==========================

@app.post("/desks", status_code=status.HTTP_201_CREATED)
def create_desk(desk: DeskCreate):

    for d in desks:
        if d["desk_number"] == desk.desk_number:
            raise HTTPException(
                status_code=400,
                detail="Desk number already exists"
            )

    new_desk = desk.model_dump()
    new_desk["id"] = max([d["id"] for d in desks], default=0) + 1

    desks.append(new_desk)

    return new_desk


@app.get("/desks")
def get_desks(
    zone_keyword: Optional[str] = Query(None),
    max_price: Optional[float] = Query(None),
    status_filter: Optional[str] = Query(None, alias="status")
):
    result = desks

    if zone_keyword:
        result = [
            d for d in result
            if zone_keyword.lower() in d["zone"].lower()
        ]

    if max_price is not None:
        result = [
            d for d in result
            if d["price_per_day"] <= max_price
        ]

    if status_filter:
        result = [
            d for d in result
            if d["status"] == status_filter
        ]

    return result


@app.get("/desks/{desk_id}")
def get_desk(desk_id: int):

    desk = find_desk(desk_id)

    if not desk:
        raise HTTPException(
            status_code=404,
            detail="Desk not found"
        )

    return desk


@app.put("/desks/{desk_id}")
def update_desk(desk_id: int, desk: DeskCreate):

    old = find_desk(desk_id)

    if not old:
        raise HTTPException(
            status_code=404,
            detail="Desk not found"
        )

    for d in desks:
        if d["desk_number"] == desk.desk_number and d["id"] != desk_id:
            raise HTTPException(
                status_code=400,
                detail="Desk number already exists"
            )

    old.update(desk.model_dump())

    return old


@app.delete("/desks/{desk_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_desk(desk_id: int):

    desk = find_desk(desk_id)

    if not desk:
        raise HTTPException(
            status_code=404,
            detail="Desk not found"
        )

    desks.remove(desk)

    return Response(status_code=status.HTTP_204_NO_CONTENT)

# ==========================
# Booking APIs
# ==========================

@app.post("/bookings", status_code=status.HTTP_201_CREATED)
def create_booking(data: BookingCreate):

    desk = find_desk(data.desk_id)

    if not desk:
        raise HTTPException(
            status_code=404,
            detail="Desk not found"
        )

    if desk["status"] != "AVAILABLE":
        raise HTTPException(
            status_code=400,
            detail="Desk is not available"
        )

    # Overbooking
    for booking in bookings:
        if (
            booking["desk_id"] == data.desk_id
            and booking["booking_date"] == str(data.booking_date)
        ):
            raise HTTPException(
                status_code=400,
                detail="Desk already booked on this date"
            )

    new_booking = data.model_dump()

    new_booking["booking_date"] = str(new_booking["booking_date"])

    new_booking["id"] = max([b["id"] for b in bookings], default=0) + 1

    bookings.append(new_booking)

    return new_booking


@app.get("/bookings")
def get_bookings():
    return bookings