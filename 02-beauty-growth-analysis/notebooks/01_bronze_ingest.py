# Databricks notebook source
# MAGIC %md
# MAGIC # 01. Bronze 적재
# MAGIC
# MAGIC 볼륨(`raw`)에 올린 월별 CSV를 원본 그대로 `bronze_events` 테이블에 적재한다.
# MAGIC
# MAGIC - 타입 변환 없이 모든 컬럼을 문자열로 읽는다. (변환·정제는 Silver에서)
# MAGIC - 추적용 메타데이터 컬럼 `_source_file`, `_ingested_at`을 붙인다.

# COMMAND ----------

from pyspark.sql import functions as F

RAW_PATH = "/Volumes/workspace/beauty_growth/raw/"
BRONZE_TABLE = "workspace.beauty_growth.bronze_events"

# COMMAND ----------

bronze_df = (
    spark.read
    .option("header", True)
    .csv(RAW_PATH)
    .withColumn("_source_file", F.col("_metadata.file_path"))
    .withColumn("_ingested_at", F.current_timestamp())
)

bronze_df.write.mode("overwrite").saveAsTable(BRONZE_TABLE)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 적재 확인

# COMMAND ----------

# MAGIC %sql
# MAGIC -- 이벤트 종류별 건수
# MAGIC SELECT event_type, COUNT(*) AS cnt
# MAGIC FROM workspace.beauty_growth.bronze_events
# MAGIC GROUP BY event_type
# MAGIC ORDER BY cnt DESC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- 파일별 적재 건수
# MAGIC SELECT _source_file, COUNT(*) AS cnt
# MAGIC FROM workspace.beauty_growth.bronze_events
# MAGIC GROUP BY _source_file
# MAGIC ORDER BY _source_file
