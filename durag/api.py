from ninja import NinjaAPI

api = NinjaAPI(title="DuRag API")

api.add_router("/documents", "documents.api.documents_router")
api.add_router("", "documents.api.intelligence_router")
