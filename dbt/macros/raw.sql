{# Read one of the untouched Olist files in data/raw (gzip CSV, every column as text). #}
{% macro raw(file) -%}
    read_csv('{{ var("raw_path") }}/{{ file }}.csv.gz', header = true, all_varchar = true)
{%- endmacro %}
