
# Central configuration for data quality rules

DATASET_RULES = {

    "customers": {
        "required_columns": [
            "customer_id",
            "customer_unique_id",
            "customer_zip_code_prefix",
            "customer_city",
            "customer_state"
        ],

        "primary_key": "customer_id",

        "allowed_null_columns": [],

        "allowed_duplicates": []
    },

    "orders": {
        "required_columns": [
            "order_id",
            "customer_id",
            "order_status",
            "order_purchase_timestamp",
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date",
            "order_estimated_delivery_date"
        ],

        "primary_key": "order_id",

        "allowed_null_columns": [
            "order_approved_at",
            "order_delivered_carrier_date",
            "order_delivered_customer_date"
        ],

        "allowed_duplicates": []
    },

    "payments": {
        "required_columns": [
            "order_id",
            "payment_sequential",
            "payment_type",
            "payment_installments",
            "payment_value"
        ],

        "primary_key": None,

        "allowed_null_columns": [],

        "allowed_duplicates": []
    }
}

# Business rules

ALLOWED_ORDER_STATUSES = [
    "delivered",
    "shipped",
    "canceled",
    "unavailable",
    "invoiced",
    "processing",
    "created",
    "approved"
]

ALLOWED_PAYMENT_TYPES = [
    "credit_card",
    "boleto",
    "voucher",
    "debit_card",
    "not_defined"
]
