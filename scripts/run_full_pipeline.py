"""Full medallion run: bronze view, silver tables, eight gold tables, quality log and reconciliation.
Writes output/gold/*.parquet and output/metrics/bundle.json. Set CHATHOUSE_DATA_GLOB to the Parquet path."""
import glob, json, os, time
from pathlib import Path
import duckdb
ROOT=Path(__file__).resolve().parents[1]; DATA_GLOB=os.environ.get("CHATHOUSE_DATA_GLOB", str(ROOT/"*.parquet")); HEAVY_IP_MIN_CONVS=100
GOLD=ROOT/"output"/"gold"; OUT_DIR=ROOT/"output"/"gold"; OUT=ROOT/"output"/"metrics"
files=sorted(glob.glob(DATA_GLOB)); assert files, 'No Parquet files match the data path'
(ROOT/"output"/"gold").mkdir(parents=True, exist_ok=True); (ROOT/"output"/"tmp").mkdir(parents=True, exist_ok=True)
con=duckdb.connect(str(ROOT/"output"/"chat.duckdb"))
con.execute("SET TimeZone='UTC'"); con.execute("SET memory_limit='5GB'"); con.execute(f"SET temp_directory='{ROOT/'output'/'tmp'}'"); con.execute("SET threads=2")
sql=lambda q: con.sql(q).fetchall()
timings={}
t0=time.time()
con.execute(f"create or replace view bronze as select * from read_parquet({files!r}, filename=true)")
t=time.time()
con.execute("""
create or replace view stg_conversations as
select conversation[1].turn_identifier as conversation_id,
       conversation_hash, model, timestamp as ts_utc, cast(timestamp as date) as event_date,
       turn, language,
       coalesce(country, 'Unknown') as country,
       coalesce(state, 'Unknown') as state,
       hashed_ip,
       header."user-agent" as user_agent,
       toxic, redacted,
       len(conversation) as utterance_count,
       coalesce(trim(conversation[1].content), '') = '' as empty_first_input,
       len(list_filter(openai_moderation, lambda m: m.flagged)) > 0 as moderation_flagged,
       list_max(list_transform(detoxify_moderation, lambda d: d.toxicity)) as max_toxicity
from bronze
""")

con.execute(f"""
create or replace table dim_user_proxy as
select hashed_ip,
       count(*) as conversations,
       min(ts_utc) as first_seen_utc,
       max(ts_utc) as last_seen_utc,
       min(event_date) as first_seen_date,
       count(*) >= {HEAVY_IP_MIN_CONVS} as is_heavy_ip
from stg_conversations
where not empty_first_input
group by hashed_ip
""")

con.execute("""
create or replace table silver_conversations as
select s.*, coalesce(d.is_heavy_ip, false) as is_heavy_ip
from stg_conversations s
left join dim_user_proxy d using (hashed_ip)
""")

con.execute("""
create or replace table silver_utterances as
select x.*, c.model
from (
    select cid as conversation_id, u.turn_identifier, u.role, u.language,
           u.toxic, u.redacted, u.timestamp as ts_utc, u.hashed_ip,
           coalesce(u.country, 'Unknown') as country,
           len(u.content) as char_len,
           len(string_split(trim(u.content), ' ')) as word_count,
           coalesce(trim(u.content), '') = '' as is_empty
    from (select conversation[1].turn_identifier as cid, unnest(conversation) as u from bronze)
) x
left join silver_conversations c on c.conversation_id = x.conversation_id
""")

con.execute("create or replace view valid_conversations as select * from silver_conversations where not empty_first_input")


con.execute("""
create or replace table gold_daily_activity as
select event_date,
       count(*) as conversations,
       count(distinct hashed_ip) as active_hashed_ips,
       count(distinct hashed_ip) filter (where not is_heavy_ip) as active_hashed_ips_excl_heavy,
       count(*) filter (where is_heavy_ip) as heavy_ip_conversations,
       avg(turn) as avg_turns,
       avg((turn > 1)::int) as multi_turn_rate
from valid_conversations group by 1 order by 1
""")

con.execute("""
create or replace table gold_model_mix_daily as
select event_date, model, count(*) as conversations,
       count(*) * 1.0 / sum(count(*)) over (partition by event_date) as share_of_day
from valid_conversations group by 1, 2 order by 1, 2
""")

con.execute("""
create or replace table gold_turns_distribution as
select case when turn = 1 then '1' when turn <= 3 then '2-3' when turn <= 10 then '4-10' else 'Over 10' end as turn_bucket,
       min(turn) as bucket_floor, count(*) as conversations
from valid_conversations group by 1 order by 2
""")

con.execute("""
create or replace table gold_language_mix as
select language, count(*) as conversations, count(*) * 1.0 / sum(count(*)) over () as share
from valid_conversations group by 1 order by 2 desc
""")

con.execute("""
create or replace table gold_country_mix as
select country, count(*) as conversations, count(*) * 1.0 / sum(count(*)) over () as share
from valid_conversations group by 1 order by 2 desc
""")

con.execute("""
create or replace table gold_hourly_pattern as
select isodow(ts_utc) as iso_weekday, extract(hour from ts_utc)::int as hour_utc, count(*) as conversations
from valid_conversations group by 1, 2 order by 1, 2
""")

con.execute("""
create or replace table gold_return_rates as
with activity as (select distinct hashed_ip, event_date from valid_conversations),
     cutoff as (select max(event_date) - 7 as last_cohort from valid_conversations)
select d.first_seen_date as cohort_date,
       count(distinct d.hashed_ip) as new_hashed_ips,
       count(distinct a.hashed_ip) as returned_within_7_days,
       count(distinct a.hashed_ip) * 1.0 / count(distinct d.hashed_ip) as return_rate_7d
from dim_user_proxy d
left join activity a
  on a.hashed_ip = d.hashed_ip and a.event_date > d.first_seen_date and a.event_date <= d.first_seen_date + 7
where d.first_seen_date <= (select last_cohort from cutoff)
group by 1 order by 1
""")

con.execute("""
create or replace table gold_user_concentration as
select case when conversations = 1 then '1' when conversations <= 5 then '2-5' when conversations <= 20 then '6-20'
            when conversations <= 100 then '21-100' when conversations <= 1000 then '101-1,000' else 'Over 1,000' end as conversations_per_ip,
       min(conversations) as bucket_floor,
       count(*) as hashed_ips, sum(conversations) as conversations
from dim_user_proxy group by 1 order by 2
""")


for t in ["gold_daily_activity","gold_model_mix_daily","gold_turns_distribution","gold_language_mix","gold_country_mix","gold_hourly_pattern","gold_return_rates","gold_user_concentration"]:
    con.execute(f"copy {t} to '{OUT_DIR}/{t}.parquet' (format parquet)")
timings["Silver+gold build"]=round(time.time()-t0,1)
print("silver and gold done", timings, flush=True)

# ---- metrics

rows = dict(
    bronze_conv=sql("select count(*) from bronze")[0][0],
    bronze_utt=int(sql("select sum(len(conversation)) from bronze")[0][0]),
    silver_conv=sql("select count(*) from silver_conversations")[0][0],
    silver_utt=sql("select count(*) from silver_utterances")[0][0],
    valid_conv=sql("select count(*) from silver_conversations where not empty_first_input")[0][0],
    dim_user=sql("select count(*) from dim_user_proxy")[0][0],
)
span = [str(x) for x in sql("select min(ts_utc), max(ts_utc) from silver_conversations")[0]]
distinct = dict(zip(["models", "languages", "countries", "days"], sql(
    "select count(distinct model), count(distinct language), count(distinct country), count(distinct event_date) from silver_conversations")[0]))
cols = [r[0] for r in sql("describe bronze")]
null_rates = {c: sql(f'select avg(("{c}" is null)::int) from bronze')[0][0] for c in cols}

# Data quality checks
checks = [
 ("conversation_id is unique and not null", 0.0, "select count(*)-count(distinct conversation_id)+count(*) filter (where conversation_id is null) from silver_conversations", "silver_conversations", "Uniqueness"),
 ("utterance key is unique", 0.0, "select count(*)-count(distinct (conversation_id,turn_identifier,role)) from silver_utterances", "silver_utterances", "Uniqueness"),
 ("utterance count equals twice the turn count", 0.0, "select count(*) filter (where utterance_count != 2*turn) from silver_conversations", "silver_conversations", "Consistency"),
 ("role is user or assistant", 0.0, "select count(*) filter (where role not in ('user','assistant')) from silver_utterances", "silver_utterances", "Validity"),
 ("timestamp is present", 0.0, "select count(*) filter (where ts_utc is null) from silver_conversations", "silver_conversations", "Completeness"),
 ("moderation category spellings agree", 0.0, """select count(*) filter (where m.categories."self-harm" is distinct from m.categories.self_harm
      or m.categories."hate/threatening" is distinct from m.categories.hate_threatening
      or m.categories."violence/graphic" is distinct from m.categories.violence_graphic)
      from (select unnest(openai_moderation) as m from bronze)""", "bronze", "Consistency"),
 ("first user input is not empty", 0.02, "select count(*) filter (where empty_first_input) from silver_conversations", "silver_conversations", "Validity"),
 ("conversation_hash is unique", 0.01, "select count(*)-count(distinct conversation_hash) from silver_conversations", "silver_conversations", "Uniqueness"),
 ("country is known", 0.01, "select count(*) filter (where country='Unknown') from silver_conversations", "silver_conversations", "Completeness"),
 ("state is known", 0.25, "select count(*) filter (where state='Unknown') from silver_conversations", "silver_conversations", "Completeness"),
 ("user agent is present", 0.05, "select count(*) filter (where user_agent is null) from silver_conversations", "silver_conversations", "Completeness"),
]
dq = []
for name, limit, q, table, dim in checks:
    failed = int(con.sql(q).fetchall()[0][0]); total = int(con.sql(f"select count(*) from {table}").fetchall()[0][0])
    share = failed / total
    dq.append(dict(check=name, failed=failed, total=total, share=share, limit=limit,
                   status="PASS" if share <= limit else "FAIL", dimension=dim))

# Gold reconciliation against silver
g = lambda t: f"read_parquet('{GOLD}/{t}.parquet')"
valid = "select count(*) from silver_conversations where not empty_first_input"
recon = []
def rec(name, gold_q, silver_q):
    a, b = int(sql(gold_q)[0][0]), int(sql(silver_q)[0][0])
    recon.append(dict(check=name, gold=a, silver=b, match=a == b))
for t in ["gold_daily_activity", "gold_model_mix_daily", "gold_language_mix", "gold_country_mix",
          "gold_hourly_pattern", "gold_turns_distribution", "gold_user_concentration"]:
    rec(f"{t}: conversations", f"select sum(conversations) from {g(t)}", valid)
rec("gold_user_concentration: hashed IPs", f"select sum(hashed_ips) from {g('gold_user_concentration')}", "select count(*) from dim_user_proxy")
rec("bronze to silver: conversation rows", "select count(*) from silver_conversations", "select count(*) from bronze")
rec("bronze to silver: utterance rows", "select count(*) from silver_utterances", "select sum(len(conversation)) from bronze")

out = dict(rows=rows, span=span, distinct=distinct, null_rates=null_rates, dq=dq, recon=recon, timings=timings)
for f in sorted(glob.glob(str(GOLD / "gold_*.parquet"))):
    df = con.sql(f"select * from read_parquet('{f}')").df()
    for c in df.columns:
        if str(df[c].dtype).startswith("datetime") or str(df[c].dtype) == "object":
            df[c] = df[c].astype(str)
    out[os.path.basename(f)[:-8]] = json.loads(df.to_json(orient="records"))
out["heavy"] = con.sql(f"""select count(*) as ips, count(*) filter (where conversations >= {HEAVY_IP_MIN_CONVS}) as heavy,
    sum(conversations)::bigint as convs, (sum(conversations) filter (where conversations >= {HEAVY_IP_MIN_CONVS}))::bigint as heavy_convs from dim_user_proxy""").df().to_dict("records")[0]
out["prompt"] = con.sql("select median(char_len) as med, avg(char_len) as mean, quantile_cont(char_len, 0.95) as p95 from silver_utterances where role='user'").df().to_dict("records")[0]
OUT.mkdir(parents=True, exist_ok=True)
(OUT / "bundle.json").write_text(json.dumps(out, default=str))
print("PASS", sum(d["status"] == "PASS" for d in dq), "of", len(dq), "| reconciled", sum(r["match"] for r in recon), "of", len(recon))
print(out["heavy"], out["prompt"], timings)
