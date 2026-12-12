.PHONY: all fetch silver synthetic gold test charts
all: silver synthetic gold test charts
fetch:      ; python pipeline/fetch_sources.py
silver:     ; python pipeline/extract.py
synthetic:  ; python synthetic/generate_portfolio.py
gold:       ; DO_NOT_TRACK=1 dbt build --project-dir dbt --profiles-dir dbt
test:       ; python -m pytest -q
charts:     ; python docs/render_charts.py
