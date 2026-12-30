select
    cast(user_id as integer)       as user_id,
    market,
    device,
    cast(signup_date as date)      as signup_date,
    cast(pre_sessions as integer)  as pre_sessions,
    cast(pre_lead_revenue_eur as double) as pre_lead_revenue_eur
from read_csv_auto('{{ var("raw_path") }}/users.csv')
