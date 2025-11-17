-- Custom test to ensure column values are positive
-- Usage in schema.yml:
--   tests:
--     - positive_values

{% test positive_values(model, column_name) %}

select *
from {{ model }}
where {{ column_name }} < 0

{% endtest %}
