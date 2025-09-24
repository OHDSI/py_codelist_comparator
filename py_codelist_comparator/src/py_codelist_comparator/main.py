from fastapi import FastAPI

from .api import comparison

app = FastAPI(
    title="Py Codelist Comparator API",
    description="API for comparing and adjudicating OMOP Concept Sets.",
    version="0.1.0",
)

app.include_router(comparison.router, prefix="/api/v1", tags=["Comparison"])


@app.get("/")
def read_root():
    return {"message": "Welcome to the Py Codelist Comparator API"}
