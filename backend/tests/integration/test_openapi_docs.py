"""Integration tests for generated Swagger and OpenAPI documentation."""

import pytest
from httpx import ASGITransport, AsyncClient

from app.main import app


@pytest.mark.asyncio
async def test_swagger_ui_and_openapi_document_expose_public_api() -> None:
    """Verify documentation routes and the JWT security scheme are generated."""
    async with AsyncClient(
        transport=ASGITransport(app=app), base_url="http://testserver"
    ) as client:
        swagger = await client.get("/docs")
        openapi = await client.get("/openapi.json")
        redoc = await client.get("/redoc")

    assert swagger.status_code == 200
    assert "Swagger UI" in swagger.text
    assert redoc.status_code == 200
    assert openapi.status_code == 200
    schema = openapi.json()
    assert schema["info"]["title"] == "Medical Article Translation API"
    assert "/api/v1/auth/login" in schema["paths"]
    assert "/api/v1/articles/{article_id}" in schema["paths"]
    assert "/api/v1/articles/{article_id}/save" in schema["paths"]
    assert "/api/v1/articles/{article_id}/translate" in schema["paths"]
    assert schema["components"]["securitySchemes"]["BearerAuth"] == {
        "type": "http",
        "description": "Paste the access token returned by the login or refresh endpoint.",
        "scheme": "bearer",
        "bearerFormat": "JWT",
    }
