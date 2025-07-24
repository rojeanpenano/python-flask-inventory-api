import startup
import azure.functions as func
from wsgi import main

app = func.FunctionApp()

@app.function_name(name="FlaskAPI")
@app.route(route="{*any}", methods=["GET", "POST", "PUT", "PATCH", "DELETE"], auth_level=func.AuthLevel.ANONYMOUS)
def all_routes_handler(req: func.HttpRequest, context: func.Context) -> func.HttpResponse:
    return main(req, context)