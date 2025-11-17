-- Macro to convert cents to dollars
-- Usage: {{ cents_to_dollars('price_in_cents') }} as price_in_dollars

{% macro cents_to_dollars(column_name) %}
    ({{ column_name }}::decimal / 100)::decimal(10,2)
{% endmacro %}
