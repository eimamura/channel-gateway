import logging

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from channel_gateway.routes.health import router as health_router
from channel_gateway.routes.send import router as send_router
from channel_gateway.routes.webhook import router as webhook_router

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s %(message)s")
logger = logging.getLogger(__name__)

app = FastAPI(title="channel-gateway")
app.include_router(health_router)
app.include_router(webhook_router)
app.include_router(send_router)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    logger.error("Unhandled error: %s", exc, exc_info=True)
    return JSONResponse(status_code=500, content={"error": "internal"})
