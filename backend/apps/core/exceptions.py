"""Manejador de excepciones de la API.

Los servicios de negocio usan ``django.core.exceptions.ValidationError`` para
señalar reglas incumplidas (importes inválidos, stock insuficiente, etc.). DRF
solo convierte por defecto sus propias excepciones, por lo que aquí traducimos
las validaciones de Django a respuestas HTTP 400 con un cuerpo útil.
"""
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import status
from rest_framework.response import Response
from rest_framework.views import exception_handler


def custom_exception_handler(exc, context):
    if isinstance(exc, DjangoValidationError):
        if hasattr(exc, 'message_dict'):
            data = exc.message_dict
        else:
            data = {'detail': exc.messages}
        return Response(data, status=status.HTTP_400_BAD_REQUEST)
    return exception_handler(exc, context)
