# app/schemas/common.py
from decimal import Decimal, ROUND_HALF_UP
from marshmallow import fields, validate, ValidationError, Schema


class StrippedString(fields.String):
    """
    Champ String qui strip() en chargement.
    """
    def _deserialize(self, value, attr, data, **kwargs):
        value = super()._deserialize(value, attr, data, **kwargs)
        return value.strip() if isinstance(value, str) else value


class CurrencyField(StrippedString):
    """
    Devise au format ISO 4217 (3 lettres). Ex: MAD, EUR, USD.
    Laisse passer toute devise 3 lettres (tu peux restreindre si besoin).
    """
    default_error_messages = {"invalid": "Devise invalide (3 lettres attendues)."}

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("validate", validate.Length(equal=3))
        super().__init__(*args, **kwargs)

    def _deserialize(self, value, attr, data, **kwargs):
        v = super()._deserialize(value, attr, data, **kwargs)
        if not v.isalpha() or len(v) != 3:
            raise ValidationError(self.error_messages["invalid"])
        return v.upper()


class AmountField(fields.Decimal):
    """
    Montant décimal positif avec 2 décimales (quantize), au moins 0.01.
    """
    def __init__(self, *args, **kwargs):
        kwargs.setdefault("places", 2)
        kwargs.setdefault("as_string", True)
        super().__init__(*args, **kwargs)

    def _deserialize(self, value, attr, data, **kwargs):
        dec = super()._deserialize(value, attr, data, **kwargs)
        try:
            q = dec.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except Exception as e:
            raise ValidationError("Montant invalide.") from e
        if q <= Decimal("0"):
            raise ValidationError("Le montant doit être > 0.")
        return q


class PaginationSchema(Schema):
    """
    Paramètres de pagination basiques à réutiliser.
    """
    page = fields.Integer(required=False, validate=validate.Range(min=1), missing=1)
    page_size = fields.Integer(required=False, validate=validate.Range(min=1, max=200), missing=20)
