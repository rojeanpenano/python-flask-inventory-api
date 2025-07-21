from app import app
from azure.functions import WsgiMiddleware, HttpRequest, HttpResponse, Context

def main(req: HttpRequest, context: Context) -> HttpResponse:
    return WsgiMiddleware(app.wsgi_app).handle(req, context)