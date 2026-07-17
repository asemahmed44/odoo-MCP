from fastmcp import FastMCP
import xmlrpc.client
import os

mcp = FastMCP("LVX-Odoo-Direct")

ODOO_URL = os.getenv("ODOO_URL", "")
DB = os.getenv("ODOO_DB", "")
USER = os.getenv("ODOO_USER", "")
PASSWORD = os.getenv("ODOO_PASSWORD", "")


def odoo_models():
    common = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/common")
    uid = common.authenticate(DB, USER, PASSWORD, {})
    if not uid:
        raise Exception("Odoo login failed")

    models = xmlrpc.client.ServerProxy(f"{ODOO_URL}/xmlrpc/2/object")
    return uid, models


def execute_kw(model, method, args=None, kwargs=None):
    uid, models = odoo_models()
    return models.execute_kw(
        DB,
        uid,
        PASSWORD,
        model,
        method,
        args or [],
        kwargs or {}
    )


@mcp.tool()
def check_odoo_connection():
    """Check connection to Odoo."""
    uid, _ = odoo_models()
    return {
        "status": "connected",
        "uid": uid
    }


@mcp.tool()
def search_customers(name: str, limit: int = 10):
    """Search customers in Odoo."""
    return execute_kw(
        "res.partner",
        "search_read",
        [[["name", "ilike", name], ["customer_rank", ">", 0]]],
        {
            "fields": ["id", "name", "phone", "mobile", "email", "city"],
            "limit": limit
        }
    )


@mcp.tool()
def search_products(name: str, limit: int = 10):
    """Search products in Odoo."""
    return execute_kw(
        "product.product",
        "search_read",
        [[["name", "ilike", name]]],
        {
            "fields": ["id", "name", "default_code", "list_price", "qty_available"],
            "limit": limit
        }
    )


@mcp.tool()
def search_invoices(customer_name: str = "", limit: int = 10):
    """Search customer invoices in Odoo."""
    domain = [["move_type", "=", "out_invoice"]]

    if customer_name:
        partner_ids = execute_kw(
            "res.partner",
            "search",
            [[["name", "ilike", customer_name]]],
            {"limit": 20}
        )

        if not partner_ids:
            return []

        domain.append(["partner_id", "in", partner_ids])

    return execute_kw(
        "account.move",
        "search_read",
        [domain],
        {
            "fields": [
                "id",
                "name",
                "partner_id",
                "invoice_date",
                "amount_total",
                "amount_residual",
                "state",
                "payment_state",
            ],
            "limit": limit,
            "order": "invoice_date desc",
        }
    )


@mcp.tool()
def inspect_model(model_name: str):
    """Inspect fields of any Odoo model."""
    return execute_kw(
        model_name,
        "fields_get",
        [],
        {
            "attributes": [
                "string",
                "type",
                "required",
                "readonly",
                "relation"
            ]
        }
    )


@mcp.tool()
def search_records(
    model_name: str,
    domain: list,
    fields: list,
    limit: int = 10,
    order: str = ""
):
    """
    Search any Odoo model.

    Example:
    model_name: crm.lead
    domain: [["type", "=", "opportunity"]]
    fields: ["id", "name", "stage_id", "create_date"]
    limit: 5
    order: create_date desc
    """
    kwargs = {
        "fields": fields,
        "limit": limit
    }

    if order:
        kwargs["order"] = order

    return execute_kw(
        model_name,
        "search_read",
        [domain],
        kwargs
    )


@mcp.tool()
def create_record_with_approval(
    model_name: str,
    values: dict,
    approval: str = ""
):
    """
    Create any Odoo record after explicit approval.

    First call returns preview only and does not execute.
    To execute, call again with approval='APPROVE'.
    """
    if approval != "APPROVE":
        return {
            "status": "approval_required",
            "executed": False,
            "action": "create",
            "model": model_name,
            "values": values,
            "message": "This action was NOT executed. Ask the user for approval, then call again with approval='APPROVE'."
        }

    record_id = execute_kw(
        model_name,
        "create",
        [values]
    )

    return {
        "status": "created",
        "executed": True,
        "model": model_name,
        "record_id": record_id
    }


@mcp.tool()
def update_record_with_approval(
    model_name: str,
    record_id: int,
    values: dict,
    approval: str = ""
):
    """
    Update any Odoo record after explicit approval.

    First call returns preview only and does not execute.
    To execute, call again with approval='APPROVE'.
    """
    if approval != "APPROVE":
        return {
            "status": "approval_required",
            "executed": False,
            "action": "update",
            "model": model_name,
            "record_id": record_id,
            "values": values,
            "message": "This action was NOT executed. Ask the user for approval, then call again with approval='APPROVE'."
        }

    result = execute_kw(
        model_name,
        "write",
        [[record_id], values]
    )

    return {
        "status": "updated",
        "executed": True,
        "model": model_name,
        "record_id": record_id,
        "result": result
    }


@mcp.tool()
def delete_record_with_approval(
    model_name: str,
    record_id: int,
    approval: str = ""
):
    """
    Delete any Odoo record after explicit approval.

    This is dangerous.
    First call returns preview only and does not execute.
    To execute, call again with approval='APPROVE'.
    """
    if approval != "APPROVE":
        return {
            "status": "approval_required",
            "executed": False,
            "action": "delete",
            "model": model_name,
            "record_id": record_id,
            "message": "This action was NOT executed. This may permanently delete the record. Ask the user for approval, then call again with approval='APPROVE'."
        }

    result = execute_kw(
        model_name,
        "unlink",
        [[record_id]]
    )

    return {
        "status": "deleted",
        "executed": True,
        "model": model_name,
        "record_id": record_id,
        "result": result
    }


@mcp.tool()
def archive_record_with_approval(
    model_name: str,
    record_id: int,
    approval: str = ""
):
    """
    Archive or deactivate a record after explicit approval.

    Safer than delete if the model supports the active field.
    First call returns preview only and does not execute.
    To execute, call again with approval='APPROVE'.
    """
    if approval != "APPROVE":
        return {
            "status": "approval_required",
            "executed": False,
            "action": "archive",
            "model": model_name,
            "record_id": record_id,
            "message": "This action was NOT executed. Ask the user for approval, then call again with approval='APPROVE'."
        }

    result = execute_kw(
        model_name,
        "write",
        [[record_id], {"active": False}]
    )

    return {
        "status": "archived",
        "executed": True,
        "model": model_name,
        "record_id": record_id,
        "result": result
    }


@mcp.tool()
def call_method_with_approval(
    model_name: str,
    method_name: str,
    args: list = None,
    kwargs: dict = None,
    approval: str = ""
):
    """
    Call any Odoo model method after explicit approval.

    This is the strongest implementer tool.

    Examples:
    Confirm sale order:
    model_name: sale.order
    method_name: action_confirm
    args: [[order_id]]

    Post invoice:
    model_name: account.move
    method_name: action_post
    args: [[invoice_id]]

    First call returns preview only and does not execute.
    To execute, call again with approval='APPROVE'.
    """
    args = args or []
    kwargs = kwargs or {}

    if approval != "APPROVE":
        return {
            "status": "approval_required",
            "executed": False,
            "action": "call_method",
            "model": model_name,
            "method": method_name,
            "args": args,
            "kwargs": kwargs,
            "message": "This action was NOT executed. Ask the user for approval, then call again with approval='APPROVE'."
        }

    result = execute_kw(
        model_name,
        method_name,
        args,
        kwargs
    )

    return {
        "status": "method_executed",
        "executed": True,
        "model": model_name,
        "method": method_name,
        "result": result
    }


if __name__ == "__main__":
    mcp.run(
        transport="sse",
        host="0.0.0.0",
        port=8000
    )
