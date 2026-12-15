from fastapi import APIRouter

router = APIRouter()


@router.get(
    "/health",
    summary="Comprobar el estado de la API",
    description=(
        "Devuelve `status: ok` si la API está en marcha. No recibe parámetros "
        "y sirve para verificar que el servicio responde."
    ),
    responses={
        200: {
            "description": "La API está activa.",
            "content": {
                "application/json": {
                    "example": {"status": "ok", "service": "ImageCraft API"}
                }
            },
        },
    },
)
def health_check():
    """Comprueba que la API está activa."""
    return {"status": "ok", "service": "ImageCraft API"}
