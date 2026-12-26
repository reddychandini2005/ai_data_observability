
CREATE TABLE public.customers (
    customer_id VARCHAR(255) PRIMARY KEY,
    customer_unique_id VARCHAR(255) NOT NULL,
    customer_zip_code_prefix INTEGER,
    customer_city VARCHAR(255),
    customer_state VARCHAR(255)
);

CREATE TABLE public.orders (
    order_id VARCHAR(255) PRIMARY KEY,
    customer_id VARCHAR(255) NOT NULL REFERENCES public.customers(customer_id),
    order_status VARCHAR(50) NOT NULL,
    order_purchase_timestamp TIMESTAMP,
    order_approved_at TIMESTAMP,
    order_delivered_carrier_date TIMESTAMP,
    order_delivered_customer_date TIMESTAMP,
    order_estimated_delivery_date TIMESTAMP
);

CREATE TABLE public.payments (
    order_id VARCHAR(255) NOT NULL REFERENCES public.orders(order_id),
    payment_sequential INTEGER NOT NULL,
    payment_type VARCHAR(50) NOT NULL,
    payment_installments INTEGER,
    payment_value NUMERIC NOT NULL,
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE TABLE public.ingestion_audit (
    audit_id BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    run_id UUID NOT NULL,
    dataset_name VARCHAR(50) NOT NULL,
    source_file VARCHAR(255) NOT NULL,
    start_time TIMESTAMP NOT NULL,
    end_time TIMESTAMP,
    source_records BIGINT,
    loaded_records BIGINT,
    status VARCHAR(20) NOT NULL,
    error_message TEXT,
    duration_seconds NUMERIC(12,3),
    deleted_records BIGINT NOT NULL DEFAULT 0,
    inserted_records BIGINT NOT NULL DEFAULT 0,
    updated_records BIGINT NOT NULL DEFAULT 0
);

CREATE TABLE public.ingestion_watermarks (
    dataset_name VARCHAR(50) PRIMARY KEY,
    last_successful_run_id UUID,
    last_source_records BIGINT,
    last_processed_at TIMESTAMP,
    source_fingerprint VARCHAR(255),
    status VARCHAR(50) NOT NULL DEFAULT 'INITIALIZED'
);

-- Seed one customer for rollback and insert tests.
INSERT INTO public.customers (
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix,
    customer_city,
    customer_state
)
VALUES (
    'CI_CUSTOMER_001',
    'CI_UNIQUE_001',
    50000,
    'hyderabad',
    'TS'
);

-- Initialize all three dataset watermarks.
INSERT INTO public.ingestion_watermarks (dataset_name)
VALUES ('customers'), ('orders'), ('payments');
