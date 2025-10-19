# app/schemas/auth.py
from marshmallow import Schema, fields, validate, validates_schema, ValidationError


class RegisterSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True)
    nom = fields.String(required=False, allow_none=True, load_default=None)
    prenom = fields.String(required=False, allow_none=True, load_default=None)
    role = fields.String(
        required=False,
        load_default="user",
        validate=validate.OneOf(["user", "admin"]),
    )


class LoginSchema(Schema):
    email = fields.Email(required=True)
    password = fields.String(required=True, load_only=True)


class ForgotPasswordSchema(Schema):
    email = fields.Email(required=True)


class ResetPasswordSchema(Schema):
    token = fields.String(required=False, allow_none=True)
    code = fields.String(required=False, allow_none=True, validate=validate.Length(max=10))
    new_password = fields.String(required=True, load_only=True, validate=validate.Length(min=8, max=255))
    confirm_password = fields.String(required=True, load_only=True)

    @validates_schema
    def validate_token_or_code(self, data, **kwargs):
        if not data.get("token") and not data.get("code"):
            raise ValidationError("Fournir au moins 'token' OU 'code'.", field_name="token")
        if data.get("new_password") != data.get("confirm_password"):
            raise ValidationError("Les mots de passe ne correspondent pas.", field_name="confirm_password")


class UpdateProfileSchema(Schema):
    nom = fields.String(required=False, validate=validate.Length(min=1, max=120))
    prenom = fields.String(required=False, validate=validate.Length(min=1, max=120))
    telephone = fields.String(required=False, allow_none=True, validate=validate.Length(max=30))
    # changement email possible si non utilisé par un autre utilisateur (logique côté service)
    email = fields.Email(required=False, validate=validate.Length(max=255))
    # changement mot de passe optionnel
    password = fields.String(required=False, load_only=True, validate=validate.Length(min=8, max=255))
