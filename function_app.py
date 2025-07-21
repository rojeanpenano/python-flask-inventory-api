import startup
import azure.functions as func
from wsgi import main

app = func.FunctionApp()

@app.function_name(name="FlaskAPI")
@app.route(route="products", methods=["GET", "POST"])
def products_handler(req: func.HttpRequest, context: func.Context) -> func.HttpResponse:
    return main(req, context)

@app.function_name(name="FlaskAPIWithID")
@app.route(route="products/{product_id}", methods=["DELETE", "PUT", "PATCH"])
def products_with_id_handler(req: func.HttpRequest, context: func.Context) -> func.HttpResponse:
    return main(req, context)