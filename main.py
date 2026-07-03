from fastapi import FastAPI, HTTPException, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from datetime import datetime

app = FastAPI()

# 1. Dữ liệu ban đầu giả lập trong bộ nhớ tạm
orders_db = [
    {"id": 1, "code": "SP001", "status": "PENDING"},
    {"id": 2, "code": "SP002", "status": "DELIVERED"}
]

# Hàm helper để tạo cấu trúc Unified Envelope 6 trường
def create_unified_response(status_code: int, message: str, data: any = None, error: any = None, path: str = ""):
    return {
        "statusCode": status_code,
        "message": message,
        "data": data,
        "error": error,
        "timestamp": datetime.utcnow().isoformat() + "Z",
        "path": path
    }

# =====================================================================
# BỘ LỌC EXCEPTION HANDLER TOÀN CỤC (GLOBAL HANDLERS)
# =====================================================================

# A. Xử lý lỗi Validation (Dữ liệu đầu vào không hợp lệ)
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    status_code = status.HTTP_422_UNPROCESSABLE_ENTITY
    response_body = create_unified_response(
        status_code=status_code,
        message="Dữ liệu yêu cầu không hợp lệ (Validation Error)",
        error=exc.errors(),
        path=request.url.path
    )
    return JSONResponse(status_code=status_code, content=response_body)

# B. Xử lý lỗi HTTP chủ động (400, 404, 403, v.v.)
@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    response_body = create_unified_response(
        status_code=exc.status_code,
        message=exc.detail,
        error=status.PHRASES.get(exc.status_code, "HTTP Error"),
        path=request.url.path
    )
    return JSONResponse(status_code=exc.status_code, content=response_body)

# C. Xử lý lỗi Hệ thống Runtime (Chống crash và bảo mật)
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    status_code = status.HTTP_500_INTERNAL_SERVER_ERROR
    response_body = create_unified_response(
        status_code=status_code,
        message="Hệ thống gặp lỗi bất ngờ. Vui lòng thử lại sau!",
        error=str(exc),
        path=request.url.path
    )
    return JSONResponse(status_code=status_code, content=response_body)


# =====================================================================
# API ENDPOINT HỦY ĐƠN HÀNG
# =====================================================================

@app.delete("/orders/{order_id}")
async def cancel_order(order_id: int, request: Request):
    # Tìm kiếm đơn hàng trong "database" tạm thời
    order = next((item for item in orders_db if item["id"] == order_id), None)
    
    # Trường hợp 1: order_id không tồn tại -> Lỗi 404
    if not order:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, 
            detail=f"Đơn hàng với ID {order_id} không tồn tại trên hệ thống!"
        )
        
    # Trường hợp 2: Đơn hàng đã ở trạng thái DELIVERED -> Lỗi 400
    if order["status"] == "DELIVERED":
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST, 
            detail="Không thể hủy đơn hàng vì đơn hàng đã được giao thành công (DELIVERED)!"
        )
        
    # Trường hợp 3: Đơn hàng tồn tại và đang PENDING -> Hủy thành công
    if order["status"] == "PENDING":
        order["status"] = "CANCELLED"
        
        # Đóng gói dữ liệu thành công theo đúng cấu trúc contract 6 trường
        success_response = create_unified_response(
            status_code=status.HTTP_200_OK,
            message="Hủy đơn hàng thành công!",
            data=order,
            path=request.url.path
        )
        return JSONResponse(status_code=status.HTTP_200_OK, content=success_response)