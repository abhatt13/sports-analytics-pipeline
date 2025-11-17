-- Macro to return NBA team IDs for filtering
-- Usage: where team_id in {{ get_nba_teams() }}

{% macro get_nba_teams() %}
    ('1610612738', '1610612759')
{% endmacro %}
