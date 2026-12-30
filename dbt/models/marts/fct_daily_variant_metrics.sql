-- Daily metrics by variant, for spotting novelty effects over time.
select
    s.session_date                                   as metric_date,
    a.variant,
    count(distinct s.session_id)                     as sessions,
    count(distinct l.lead_id)                        as leads,
    count(distinct l.lead_id) * 1.0
        / nullif(count(distinct s.session_id), 0)    as leads_per_session
from {{ ref('stg_sessions') }} s
join {{ ref('stg_assignments') }} a using (user_id)
left join {{ ref('stg_leads') }} l using (session_id)
group by 1, 2
