select
    cast(lead_id as bigint)           as lead_id,
    cast(session_id as bigint)        as session_id,
    cast(user_id as integer)          as user_id,
    cast(session_date as date)        as lead_date,
    cast(lead_value_eur as double)    as lead_value_eur
from read_csv_auto('{{ var("raw_path") }}/leads.csv')
