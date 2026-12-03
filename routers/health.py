from fastapi import APIRouter

router = APIRouter()


@router.get("/health")
def health_check():
    """Comprueba que la API está activa."""
    return {"status": "ok", "service": "ImageCraft API"}
