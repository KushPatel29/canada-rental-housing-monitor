{#- Silver (real public data) and the synthetic operator's raw exports are CSV files on disk.
    Their folders come from env vars so tests can point dbt at fixtures. -#}
{% macro silver(name) -%}
read_csv('{{ env_var("RM_SILVER", "data/silver") }}/{{ name }}.csv', header = true, all_varchar = true)
{%- endmacro %}

{% macro synthetic(name) -%}
read_csv('{{ env_var("RM_SYNTHETIC", "data/raw_synthetic") }}/{{ name }}.csv', header = true, all_varchar = true)
{%- endmacro %}
