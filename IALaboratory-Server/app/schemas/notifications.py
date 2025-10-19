# app/schemas/notifications.py
from marshmallow import Schema, fields, validate


class NotificationCreateSchema(Schema):
    """
    Création d'une notification (souvent côté admin/service).
    """
    user_id = fields.Integer(required=True)
    request_id = fields.Integer(required=False, allow_none=True)
    type = fields.String(required=True, validate=validate.OneOf([
        "info", "request_accepted", "request_rejected", "training_completed",
        "payment_required", "payment_succeeded", "payment_failed"
    ]))
    message = fields.String(required=True, validate=validate.Length(min=1))


class NotificationMarkReadSchema(Schema):
    """
    Marquer une notification comme lue.
    """
    is_read = fields.Boolean(required=True)


class NotificationSchema(Schema):
    """
    Sérialisation notification.
    """
    notification_id = fields.Integer()
    user_id = fields.Integer()
    admin_user_id = fields.Integer(allow_none=True)
    request_id = fields.Integer(allow_none=True)
    type = fields.String()
    message = fields.String()
    is_read = fields.Boolean()
    created_at = fields.DateTime()
