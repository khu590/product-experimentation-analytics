{% test unique_date_variant(model) %}
-- Each (metric_date, variant) pair must appear once.
select metric_date, variant, count(*) as n
from {{ model }}
group by 1, 2
having count(*) > 1
{% endtest %}
