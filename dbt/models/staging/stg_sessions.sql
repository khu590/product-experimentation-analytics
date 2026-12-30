select
    cast(session_id as bigint)   as session_id,
    cast(user_id as integer)     as user_id,
    cast(session_date as date)   as session_date
from read_csv_auto('{{ var("raw_path") }}/sessions.csv')
