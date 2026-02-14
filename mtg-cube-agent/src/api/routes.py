"""API routes: analyze, design, export-csv."""

from pathlib import Path

from fastapi import APIRouter, HTTPException
from fastapi.responses import PlainTextResponse, Response

from src.cube import (
    load_and_resolve,
    analyze,
    build_design_params,
    design_cube,
)
from src.cube.export_csv import export_cube_to_csv
from src.data import ScryfallClient
from src.ai import get_suggestions

from .schemas import (
    AnalyzeRequest,
    AnalyzeResponse,
    DesignRequest,
    DesignResponse,
    ExportCsvRequest,
    card_to_out,
)

router = APIRouter()


@router.get("/health")
def health() -> dict:
    return {"status": "ok"}


@router.post("/analyze", response_model=AnalyzeResponse)
def api_analyze(body: AnalyzeRequest) -> AnalyzeResponse:
    """Parse and analyze a cube list; optionally include LLM suggestions."""
    client = ScryfallClient()
    cube_list = load_and_resolve(body.list_text, client=client, format=body.format)
    report = analyze(cube_list)
    suggestions_data = None
    if body.include_suggestions:
        result = get_suggestions(report, cube_list)
        suggestions_data = {"text": result.text, "error": result.error}
    cards_out = [card_to_out(c) for c in cube_list.cards]
    return AnalyzeResponse(
        report=report.to_dict(),
        suggestions=suggestions_data,
        cards=cards_out,
        not_found=cube_list.not_found,
    )


@router.post("/design", response_model=DesignResponse)
def api_design(body: DesignRequest) -> DesignResponse:
    """Generate a cube list from parameters (size, rarity, time period)."""
    params = build_design_params(
        size=body.size,
        rarity=body.rarity,
        release_year_min=body.release_year_min,
        release_year_max=body.release_year_max,
        format_legal=body.format_legal,
    )
    client = ScryfallClient()
    cube_list = design_cube(params, client, seed=body.seed)
    return DesignResponse(
        cards=[card_to_out(c) for c in cube_list.cards],
        not_found=cube_list.not_found,
    )


@router.post("/export-csv")
def api_export_csv(body: ExportCsvRequest) -> Response:
    """Return a Cube Cobra–compatible CSV file for the given cards."""
    if not body.cards:
        raise HTTPException(status_code=400, detail="cards list is empty")
    csv_str = export_cube_to_csv(body.cards)
    return Response(
        content=csv_str,
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=cube.csv"},
    )
