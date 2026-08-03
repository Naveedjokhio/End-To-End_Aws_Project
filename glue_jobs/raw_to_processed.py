"""
Glue ETL Job: bronze/ k JSON files ko padh kar clean/structured Parquet
format mein silver/ mein likhta hai.

Yeh job Glue console se ya `aws glue start-job-run` se manually trigger
hoga (abhi k liye) — aage Kestra se schedule karenge.

FIX (Aug 2026): Raw folder mein har ingestion run se nayi JSON file ban rahi
hai, isliye same match_id/series_id ke multiple duplicate records aa rahe
the processed table mein. Ab window function se sirf latest record
(processed_at k hisaab se) per ID rakha ja raha hai.

RENAME (Aug 2026): Medallion architecture naming apply ki — raw/ -> bronze/,
processed/ -> silver/ (S3 paths, aur inko Glue crawlers/catalog mein bhi
usi hisaab se re-point karna hoga).
"""

import sys
from awsglue.transforms import *
from awsglue.utils import getResolvedOptions
from pyspark.context import SparkContext
from awsglue.context import GlueContext
from awsglue.job import Job
from pyspark.sql.functions import col, explode, current_timestamp, row_number, desc, to_json
from pyspark.sql.window import Window

args = getResolvedOptions(sys.argv, ["JOB_NAME", "S3_BUCKET"])

sc = SparkContext()
glueContext = GlueContext(sc)
spark = glueContext.spark_session
job = Job(glueContext)
job.init(args["JOB_NAME"], args)

bucket = args["S3_BUCKET"]


def dedupe_by_key(df, key_col: str):
    """
    Same key_col (match_id / series_id) ki multiple copies mein se
    sirf sabse latest processed_at wali row rakhta hai.
    """
    window_spec = Window.partitionBy(key_col).orderBy(desc("processed_at"))
    return (
        df.withColumn("row_num", row_number().over(window_spec))
        .filter(col("row_num") == 1)
        .drop("row_num")
    )


# ---------------------------------------------------------------------
# 1. Matches (batch) — Bronze JSON -> Silver Parquet
# ---------------------------------------------------------------------
matches_raw_path = f"s3://{bucket}/bronze/batch/matches/"
matches_df = (
    spark.read
    .option("multiline", "true")
    .option("recursiveFileLookup", "true")
    .json(matches_raw_path)
)

# 'data' array ke andar asli match records hain, unko explode/flatten karo
matches_flat = matches_df.select(explode(col("data")).alias("match")).select(
    col("match.id").alias("match_id"),
    col("match.name").alias("match_name"),
    col("match.matchType").alias("match_type"),
    col("match.status").alias("status"),
    col("match.venue").alias("venue"),
    col("match.date").alias("match_date"),
    col("match.dateTimeGMT").alias("date_time_gmt"),
    col("match.teams").alias("teams"),
    col("match.series_id").alias("series_id"),
    col("match.matchStarted").alias("match_started"),
    col("match.matchEnded").alias("match_ended"),
).withColumn("processed_at", current_timestamp())

matches_flat = dedupe_by_key(matches_flat, "match_id")

matches_flat.write.mode("overwrite").parquet(f"s3://{bucket}/silver/matches/")

# ---------------------------------------------------------------------
# 2. Series (batch) — Bronze JSON -> Silver Parquet
# ---------------------------------------------------------------------
series_raw_path = f"s3://{bucket}/bronze/batch/series/"
series_df = (
    spark.read
    .option("multiline", "true")
    .option("recursiveFileLookup", "true")
    .json(series_raw_path)
)

series_flat = series_df.select(explode(col("data")).alias("series")).select(
    col("series.id").alias("series_id"),
    col("series.name").alias("series_name"),
    col("series.startDate").alias("start_date"),
    col("series.endDate").alias("end_date"),
    col("series.odi").alias("odi_count"),
    col("series.t20").alias("t20_count"),
    col("series.test").alias("test_count"),
    col("series.squads").alias("squads_count"),
    col("series.matches").alias("matches_count"),
).withColumn("processed_at", current_timestamp())

series_flat = dedupe_by_key(series_flat, "series_id")

series_flat.write.mode("overwrite").parquet(f"s3://{bucket}/silver/series/")

# ---------------------------------------------------------------------
# 3. Live scorecards (streaming) — Bronze JSON -> Silver Parquet
# ---------------------------------------------------------------------
scorecards_raw_path = f"s3://{bucket}/bronze/streaming/scorecards/"
scorecards_df = (
    spark.read
    .option("multiline", "true")
    .option("recursiveFileLookup", "true")
    .json(scorecards_raw_path)
)

# Sirf successful responses lo (kuch failure/error wali files bhi ho sakti hain)
scorecards_valid = scorecards_df.filter(col("status") == "success")

scorecards_flat = scorecards_valid.select(
    col("data.id").alias("match_id"),
    col("data.name").alias("match_name"),
    col("data.status").alias("status"),
    col("data.venue").alias("venue"),
    col("data.date").alias("match_date"),
    col("data.teams").alias("teams"),
    col("data.tossWinner").alias("toss_winner"),
    col("data.tossChoice").alias("toss_choice"),
    col("data.matchStarted").alias("match_started"),
    col("data.matchEnded").alias("match_ended"),
    col("data.score").alias("score"),
).withColumn("processed_at", current_timestamp())

scorecards_flat = dedupe_by_key(scorecards_flat, "match_id")

scorecards_flat.write.mode("overwrite").parquet(f"s3://{bucket}/silver/live_scorecards/")

# ---------------------------------------------------------------------
# 4. Full scorecard (streaming) — batsman/bowler level detail
#    raw JSON -> processed Parquet
#    NOTE: yeh folder tabhi banega jab pehli baar koi live match poll hua ho,
#    isliye try/except mein wrap kiya hai taake job crash na ho agar abhi
#    tak koi live match nahi hua.
# ---------------------------------------------------------------------
try:
    full_scorecard_raw_path = f"s3://{bucket}/bronze/streaming/full_scorecard/"
    full_scorecard_df = (
        spark.read
        .option("multiline", "true")
        .option("recursiveFileLookup", "true")
        .json(full_scorecard_raw_path)
    )

    full_scorecard_valid = full_scorecard_df.filter(col("status") == "success")

    # Poora 'data' object JSON string ke roop mein store karo — batting/bowling
    # ka exact nested structure API version ke hisaab se thoda vary kar sakta
    # hai, isliye Spark se rigid schema banane ki jagah raw JSON rakhte hain
    # aur Streamlit side pe flexibly parse karte hain.
    full_scorecard_flat = full_scorecard_valid.select(
        col("data.id").alias("match_id"),
        col("data.name").alias("match_name"),
        to_json(col("data")).alias("full_data_json"),
    ).withColumn("processed_at", current_timestamp())

    full_scorecard_flat = dedupe_by_key(full_scorecard_flat, "match_id")

    full_scorecard_flat.write.mode("overwrite").parquet(f"s3://{bucket}/silver/full_scorecard/")
except Exception as e:
    print(f"Full scorecard step skip ho gaya (shayad abhi tak koi live match nahi hua): {e}")

job.commit()