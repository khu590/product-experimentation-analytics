-- One row per exposed user: the grain used for the A/B analysis.
-- Only activity on or after first exposure counts, so pre-test behaviour
-- does not leak into the outcome.
with sessions as (
    select s.user_id, count(*) as sessions
    from {{ ref('stg_sessions') }} s
    join {{ ref('stg_assignments') }} a using (user_id)
    where s.session_date >= a.first_exposure_date
    group by 1
),
leads as (
    select l.user_id, count(*) as leads, sum(l.lead_value_eur) as lead_revenue_eur
    from {{ ref('stg_leads') }} l
    join {{ ref('stg_assignments') }} a using (user_id)
    where l.lead_date >= a.first_exposure_date
    group by 1
)
select
    a.user_id,
    a.variant,
    a.first_exposure_date,
    u.market,
    u.device,
    u.pre_sessions,
    u.pre_lead_revenue_eur,
    coalesce(s.sessions, 0)                      as sessions,
    coalesce(l.leads, 0)                         as leads,
    coalesce(l.lead_revenue_eur, 0)              as lead_revenue_eur,
    case when coalesce(l.leads, 0) > 0 then 1 else 0 end as converted
from {{ ref('stg_assignments') }} a
join {{ ref('stg_users') }} u using (user_id)
left join sessions s using (user_id)
left join leads l using (user_id)
