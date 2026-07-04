from datetime import date
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

app = FastAPI()

carriers = [
    {
        "id": 1,
        "code": "GHN",
        "name": "Giao Hang Nhanh",
        "max_weight_capacity": 5000,
        "status": "ACTIVE",
    },
    {
        "id": 2,
        "code": "GHTK",
        "name": "Giao Hang Tiet Kiem",
        "max_weight_capacity": 3000,
        "status": "ACTIVE",
    },
    {
        "id": 3,
        "code": "VTP",
        "name": "Viettel Post",
        "max_weight_capacity": 10000,
        "status": "SUSPENDED",
    },
]

shipments = [
    {
        "id": 1,
        "carrier_id": 1,
        "order_reference": "ORD-2026-001",
        "total_weight": 4200,
        "dispatch_date": "2026-07-01",
        "shift": "MORNING",
    }
]


class Carrier(BaseModel):
    code: str = Field(min_length=1)
    name: str = Field(min_length=3)
    max_weight_capacity: int = Field(gt=0)  # Lớn hơn 0
    status: str = Field(min_length=1)


class Shipment(BaseModel):
    carrier_id: int
    order_reference: str = Field(min_length=1)
    total_weight: int = Field(gt=0)  # Lớn hơn 0
    dispatch_date: date
    shift: str = Field(min_length=1)


@app.post("/carriers")
def post_carriers(carrier: Carrier):
    status_valid = ["ACTIVE", "INACTIVE", "SUSPENDED"]

    code_upper = carrier.code.strip().upper()
    status_upper = carrier.status.strip().upper()

    for carrier_inp in carriers:
        if carrier_inp["code"] == code_upper:
            raise HTTPException(status_code=400, detail="Carrier code already exists")

    if status_upper not in status_valid:
        raise HTTPException(status_code=400, detail="Invalid status")

    new_carrier = {
        "id": max(c["id"] for c in carriers) + 1 if carriers else 1,
        "code": code_upper,
        "name": carrier.name.strip(),
        "max_weight_capacity": carrier.max_weight_capacity,
        "status": status_upper,
    }
    carriers.append(new_carrier)
    return {"message": "Thêm đối tác vận chuyển mới thành công", "data": new_carrier}


@app.get("/carriers")
def get_carriers(keyword: str = None, status: str = None, min_weight: int = None):
    results = carriers

    if keyword:
        kw = keyword.lower().strip()
        results = [
            c for c in results if kw in c["name"].lower() or kw in c["code"].lower()
        ]

    if status:
        results = [c for c in results if c["status"] == status.upper().strip()]

    if min_weight is not None:
        results = [c for c in results if c["max_weight_capacity"] >= min_weight]

    return results


@app.get("/carriers/{carrier_id}")
def get_carrier_by_id(carrier_id: int):
    for c in carriers:
        if c["id"] == carrier_id:
            return c
    raise HTTPException(status_code=404, detail="Carrier not found")


@app.put("/carriers/{carrier_id}")
def put_carrier(carrier_id: int, carrier_data: Carrier):
    status_valid = ["ACTIVE", "INACTIVE", "SUSPENDED"]
    code_upper = carrier_data.code.strip().upper()
    status_upper = carrier_data.status.strip().upper()

    target_carrier = None
    for c in carriers:
        if c["id"] == carrier_id:
            target_carrier = c
            break

    if not target_carrier:
        raise HTTPException(status_code=404, detail="Carrier not found")

    for c in carriers:
        if c["code"] == code_upper and c["id"] != carrier_id:
            raise HTTPException(status_code=400, detail="Carrier code already exists")

    if status_upper not in status_valid:
        raise HTTPException(status_code=400, detail="Invalid status")

    target_carrier["code"] = code_upper
    target_carrier["name"] = carrier_data.name.strip()
    target_carrier["max_weight_capacity"] = carrier_data.max_weight_capacity
    target_carrier["status"] = status_upper

    return {
        "message": "Cập nhật đối tác thành công",
        "data": target_carrier,
    }


@app.delete("/carriers/{carrier_id}")
def delete_carrier(carrier_id: int):
    global carriers
    for c in carriers:
        if c["id"] == carrier_id:
            carriers = [item for item in carriers if item["id"] != carrier_id]
            return {"message": "Xóa đối tác thành công"}

    raise HTTPException(status_code=404, detail="Carrier not found")


@app.post("/shipments")
def post_shipments(shipment: Shipment):
    shifts_valid = ["MORNING", "AFTERNOON", "NIGHT"]
    shift_upper = shipment.shift.strip().upper()

    carrier = None
    for c in carriers:
        if c["id"] == shipment.carrier_id:
            carrier = c
            break

    if not carrier:
        raise HTTPException(status_code=400, detail="Carrier không tồn tại")

    if carrier["status"] != "ACTIVE":
        raise HTTPException(
            status_code=400, detail="Đối tác được chọn đang bị đình chỉ hoạt động"
        )

    if shift_upper not in shifts_valid:
        raise HTTPException(status_code=400, detail="Ca làm việc không hợp lệ")

    if shipment.total_weight > carrier["max_weight_capacity"]:
        raise HTTPException(
            status_code=400,
            detail=f"Quá tải! Tải trọng xe tối đa là {carrier['max_weight_capacity']} kg",
        )

    date_str = str(shipment.dispatch_date)
    for s in shipments:
        if (
            s["carrier_id"] == shipment.carrier_id
            and str(s["dispatch_date"]) == date_str
            and s["shift"] == shift_upper
        ):
            raise HTTPException(
                status_code=400,
                detail="Đối tác này đã được xếp lịch trùng ca trong ngày này rồi",
            )

    new_shipment = {
        "id": max(s["id"] for s in shipments) + 1 if shipments else 1,
        "carrier_id": shipment.carrier_id,
        "order_reference": shipment.order_reference,
        "total_weight": shipment.total_weight,
        "dispatch_date": date_str,
        "shift": shift_upper,
    }
    shipments.append(new_shipment)
    return {"message": "Tạo chuyến hàng thành công", "data": new_shipment}


@app.get("/shipments")
def get_shipments():
    return shipments
