import re
from flask import jsonify


def install_contract(app):
    @app.get("/api/v1/openapi.json")
    def contract():
        paths = {}
        for rule in app.url_map.iter_rules():
            if not rule.rule.startswith("/api/") or rule.endpoint == "contract":
                continue
            args = re.findall(r"<(?:(\w+):)?(\w+)>", rule.rule)
            path = re.sub(r"<(?:\w+:)?(\w+)>", r"{\1}", rule.rule)
            desc = paths.setdefault(path, {})
            for method in sorted(rule.methods - {"OPTIONS", "HEAD"}):
                parameters = [
                    {
                        "name": name,
                        "in": "path",
                        "required": True,
                        "schema": {"type": "integer" if typ == "int" else "string"},
                    }
                    for typ, name in args
                ]
                op = dict(
                    summary=rule.endpoint,
                    parameters=parameters,
                    responses={
                        "200": {"description": "JSON yoki rastr javobi"},
                        "400": {"description": "Kiritilgan qiymatni tekshiring"},
                        "403": {"description": "Sessiya, rol yoki CSRF xatosi"},
                    },
                )
                if rule.rule.startswith("/api/v1/"):
                    op["security"] = [{"sessionCookie": []}]
                if method in ("POST", "PATCH", "DELETE"):
                    parameters.append(
                        {
                            "name": "X-CSRF-Token",
                            "in": "header",
                            "required": True,
                            "schema": {"type": "string"},
                        }
                    )
                    if method != "DELETE":
                        op["requestBody"] = {
                            "required": True,
                            "content": {
                                "application/json": {"schema": {"type": "object"}}
                            },
                        }
                desc[method.lower()] = op
        return jsonify(
            openapi="3.0.3",
            info={"title": "AGROS pilot API", "version": "1.0"},
            paths=paths,
            components={
                "securitySchemes": {
                    "sessionCookie": {
                        "type": "apiKey",
                        "in": "cookie",
                        "name": "session",
                    }
                }
            },
        )
