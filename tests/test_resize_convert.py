import io

import pytest
from PIL import Image

from services.resize_convert_service import (
    procesar_imagen,
    convertir_formato,
)


def crear_imagen():
    imagen = Image.new("RGB", (800, 600), "blue")
    salida = io.BytesIO()
    imagen.save(salida, format="PNG")
    return salida.getvalue()


# Prueba 1: redimensionado indicando solo la anchura
def test_redimensionar_anchura():
    imagen = procesar_imagen(crear_imagen(), width=400)
    assert imagen.size == (400, 300)


# Prueba 2: redimensionado indicando solo la altura
def test_redimensionar_altura():
    imagen = procesar_imagen(crear_imagen(), height=300)
    assert imagen.size == (400, 300)


# Prueba 3: redimensionado indicando ambas dimensiones
def test_redimensionar_ambas_dimensiones():
    imagen = procesar_imagen(
        crear_imagen(), width=500, height=200
    )
    assert imagen.size == (500, 200)


# Prueba 4: conversion a los formatos admitidos
@pytest.mark.parametrize("formato", ["PNG", "JPEG", "WEBP"])
def test_conversion_formato(formato):
    imagen = procesar_imagen(crear_imagen())
    resultado = convertir_formato(imagen, formato)

    with Image.open(io.BytesIO(resultado)) as convertida:
        assert convertida.format == formato


# Prueba 5: transparencia a JPEG con fondo blanco
def test_transparencia_jpeg():
    imagen = Image.new("RGBA", (100, 100), (0, 0, 0, 0))
    resultado = convertir_formato(imagen, "JPEG")

    with Image.open(io.BytesIO(resultado)) as convertida:
        assert convertida.mode == "RGB"
        assert convertida.getpixel((0, 0)) == (255, 255, 255)


# Prueba 6: compresion mediante el parametro quality
@pytest.mark.parametrize("formato", ["JPEG", "WEBP"])
def test_compresion(formato):
    imagen = Image.effect_noise((400, 300), 100).convert("RGB")

    calidad_baja = convertir_formato(imagen, formato, quality=10)
    calidad_alta = convertir_formato(imagen, formato, quality=95)

    assert len(calidad_baja) < len(calidad_alta)