import logging

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from api.routes import router
from config import settings

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

app = FastAPI(title="Clausewise API", version="1.0.0")
app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, allow_methods=["GET", "POST"], allow_headers=["*"])


@app.exception_handler(RequestValidationError)
async def validation_handler(_: Request, __: RequestValidationError):
    # Do not echo request bodies (they contain user documents) in validation errors.
    return JSONResponse(status_code=422, content={"detail": {"code": "invalid_request", "message": "The request was not valid. Check the document and analysis type."}})


app.include_router(router)
