from ninja import NinjaAPI

api = NinjaAPI(title="DuRag API")

api.add_router("/documents", "documents.api.router")
