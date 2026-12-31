from django.conf import settings
from elasticsearch import AsyncElasticsearch

es = AsyncElasticsearch(
    settings.ELASTICSEARCH_URL
)