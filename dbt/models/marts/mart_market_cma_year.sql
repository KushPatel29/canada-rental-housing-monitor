-- Gold: one row per CMA and year, the market lens. Real public data only.
with rent as (
    select
        cma_code, year,
        max(avg_rent) filter (where unit_type = '1 Bedroom')  as avg_rent_1br,
        max(avg_rent) filter (where unit_type = '2 Bedroom')  as avg_rent_2br
    from {{ ref('stg_market_rent') }}
    group by all
),

starts as (
    select cma_code, year(month) as year, sum(starts_units) as starts, count(starts_units) as months
    from {{ ref('stg_starts') }} group by all
),

completions as (
    select cma_code, year(month) as year, sum(completions_units) as completions,
           count(completions_units) as months
    from {{ ref('stg_completions') }} group by all
),

nhpi as (
    select cma_code, year(month) as year, avg(nhpi_total) as nhpi_avg
    from {{ ref('stg_nhpi') }} group by all
),

rates as (
    select year(obs_date) as year, avg(rate_pct) as mortgage_5y_pct
    from {{ ref('stg_mortgage_5y') }} group by all
),

policy as (
    select year(obs_date) as year, avg(rate_pct) as policy_rate_pct
    from {{ ref('stg_policy_rate') }} group by all
),

spine as (
    select c.cma_code, y.year
    from {{ ref('cma_reference') }} c
    cross join (select distinct year from {{ ref('stg_market_rent') }}) y
),

joined as (
    select
        s.cma_code,
        c.cma_name,
        c.province,
        c.in_operator_footprint,
        s.year,
        r.avg_rent_1br,
        r.avg_rent_2br,
        v.vacancy_rate,
        p.population,
        i.median_family_income,
        case when st.months = 12 then st.starts end              as starts,
        case when co.months = 12 then co.completions end         as completions,
        n.nhpi_avg,
        ra.mortgage_5y_pct,
        po.policy_rate_pct
    from spine s
    join {{ ref('cma_reference') }} c using (cma_code)
    left join rent r          using (cma_code, year)
    left join {{ ref('stg_vacancy') }} v    using (cma_code, year)
    left join {{ ref('stg_population') }} p using (cma_code, year)
    left join {{ ref('stg_income') }} i     using (cma_code, year)
    left join starts st       using (cma_code, year)
    left join completions co  using (cma_code, year)
    left join nhpi n          using (cma_code, year)
    left join rates ra        using (year)
    left join policy po       using (year)
)

select
    *,
    avg_rent_2br / lag(avg_rent_2br) over w - 1                              as rent_growth_2br,
    vacancy_rate - 3.0                                                       as vacancy_gap_to_balanced,
    -- CMHC's affordability yardstick: housing costs under 30% of income. Income here is the
    -- median total income of all census families (tax data), not renters only, so this
    -- understates the burden on renters (see the README's limits).
    12 * avg_rent_2br / median_family_income                                 as rent_to_income_2br,
    population - lag(population) over w                                      as population_growth,
    -- Over three years, because one year's population change can be tiny or negative (2021).
    -- Left empty when population did not grow, where the ratio has no meaning.
    case when population - lag(population, 3) over w > 0 and count(completions) over w3 = 3
         then sum(completions) over w3 / (population - lag(population, 3) over w) * 100
    end                                                                      as completions_per_100_new_residents_3y,
    nhpi_avg / lag(nhpi_avg) over w - 1                                      as nhpi_growth
from joined
window w as (partition by cma_code order by year),
       w3 as (partition by cma_code order by year rows between 2 preceding and current row)
order by cma_code, year
