"""自定义 Swagger HTML：仅使用 urls 多规范，避免与 url 并存导致 “No API definition provided”。"""

from __future__ import annotations

import json
from typing import Any

from fastapi.encoders import jsonable_encoder
from fastapi.openapi.docs import swagger_ui_default_parameters
from starlette.responses import HTMLResponse


def _html_safe_json(value: Any) -> str:
    return (
        json.dumps(value)
        .replace("<", "\\u003c")
        .replace(">", "\\u003e")
        .replace("&", "\\u0026")
    )


def get_swagger_ui_html_i18n(
    *,
    title: str,
    swagger_js_url: str = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-bundle.js",
    swagger_standalone_preset_url: str = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui-standalone-preset.js",
    swagger_css_url: str = "https://cdn.jsdelivr.net/npm/swagger-ui-dist@5/swagger-ui.css",
    swagger_favicon_url: str = "https://fastapi.tiangolo.com/img/favicon.png",
) -> HTMLResponse:
    params: dict[str, Any] = swagger_ui_default_parameters.copy()
    params.update(
        {
            # urls 多规范必须配合 StandaloneLayout，Topbar 才会加载规范；BaseLayout 会导致 “No API definition provided”
            "layout": "StandaloneLayout",
            "urls": [
                {"url": "/openapi.json", "name": "English"},
                {"url": "/openapi.zh.json", "name": "中文"},
            ],
            "urls.primaryName": "English",
        }
    )

    bundle_lines: list[str] = []
    for key, value in params.items():
        bundle_lines.append(f"{_html_safe_json(key)}: {_html_safe_json(jsonable_encoder(value))},\n")

    inner = "".join(bundle_lines)

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <link type="text/css" rel="stylesheet" href="{swagger_css_url}">
    <link rel="shortcut icon" href="{swagger_favicon_url}">
    <title>{title}</title>
    </head>
    <body>
    <div id="swagger-ui"></div>
    <script src="{swagger_js_url}"></script>
    <script src="{swagger_standalone_preset_url}"></script>
    <script>
    const ui = SwaggerUIBundle({{
    {inner}
    presets: [
        SwaggerUIBundle.presets.apis,
        SwaggerUIStandalonePreset
    ],
    }})
    </script>
    </body>
    </html>
    """
    return HTMLResponse(html)
