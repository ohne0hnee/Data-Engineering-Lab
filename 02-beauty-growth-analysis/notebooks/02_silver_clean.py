# Databricks notebook source
# MAGIC %md
# MAGIC # 02. Silver 정제
# MAGIC
# MAGIC Bronze의 문자열 데이터를 분석 가능한 형태로 정제해 `silver_events`에 저장한다.
# MAGIC
# MAGIC 1. 데이터 품질 점검 (정제 전)
# MAGIC 2. 타입 변환
# MAGIC 3. 이상치 · 결측 · 중복 처리
# MAGIC 4. 정제 결과 검증

# COMMAND ----------

from pyspark.sql import functions as F

# 원본 시각이 UTC 기준이므로 세션 시간대도 UTC로 맞춘다
spark.conf.set("spark.sql.session.timeZone", "UTC")

BRONZE_TABLE = "workspace.beauty_growth.bronze_events"
SILVER_TABLE = "workspace.beauty_growth.silver_events"

# 중복 판단 기준 컬럼
KEY_COLS = ["event_time", "event_type", "product_id", "price", "user_id", "user_session"]

bronze_df = spark.table(BRONZE_TABLE)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 1. 데이터 품질 점검 (정제 전)

# COMMAND ----------

# MAGIC %sql
# MAGIC -- 결측 · 가격 이상치 건수
# MAGIC SELECT
# MAGIC   COUNT(*) AS total_rows,
# MAGIC   COUNT_IF(brand IS NULL) AS brand_null,
# MAGIC   COUNT_IF(category_code IS NULL) AS category_code_null,
# MAGIC   COUNT_IF(user_session IS NULL) AS user_session_null,
# MAGIC   COUNT_IF(TRY_CAST(price AS DOUBLE) IS NULL) AS price_null,
# MAGIC   COUNT_IF(TRY_CAST(price AS DOUBLE) < 0) AS price_negative,
# MAGIC   COUNT_IF(TRY_CAST(price AS DOUBLE) = 0) AS price_zero
# MAGIC FROM workspace.beauty_growth.bronze_events

# COMMAND ----------

# 완전히 같은 이벤트가 여러 번 들어온 건수
bronze_count = bronze_df.count()
distinct_count = bronze_df.dropDuplicates(KEY_COLS).count()
print(f"전체 {bronze_count:,}건 / 중복 {bronze_count - distinct_count:,}건")

# COMMAND ----------

# MAGIC %md
# MAGIC ## 2. 타입 변환
# MAGIC
# MAGIC - `event_time`: `2019-10-01 00:00:00 UTC` 형식 → 끝의 ` UTC`를 지우고 timestamp로 변환
# MAGIC - ID 컬럼은 BIGINT, 가격은 DOUBLE
# MAGIC - 변환할 수 없는 값은 오류 대신 NULL이 되도록 `try_` 함수 사용

# COMMAND ----------

typed_df = bronze_df.selectExpr(
    "try_to_timestamp(regexp_replace(event_time, ' UTC$', ''), 'yyyy-MM-dd HH:mm:ss') AS event_time",
    "event_type",
    "try_cast(product_id AS BIGINT) AS product_id",
    "try_cast(category_id AS BIGINT) AS category_id",
    "category_code",
    "brand",
    "try_cast(price AS DOUBLE) AS price",
    "try_cast(user_id AS BIGINT) AS user_id",
    "user_session",
    "_source_file",
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 3. 이상치 · 결측 · 중복 처리
# MAGIC
# MAGIC | 처리 | 방법 |
# MAGIC |:--|:--|
# MAGIC | 필수값 결측 | `event_time` · `user_id` · `product_id`가 없는 행 제외 |
# MAGIC | 이벤트 종류 | 정의된 4종 외 값 제외 |
# MAGIC | 가격 이상치 | 음수 가격 제외 (가격 결측도 함께 제외) |
# MAGIC | 중복 | 기준 컬럼이 모두 같은 행은 1건만 남김 |
# MAGIC | 브랜드 결측 | 소문자 · 공백 정리 후 결측은 `unknown` |
# MAGIC | 카테고리 | `category_code`의 첫 단계를 `category_main`으로 분리, 결측은 `unknown` |

# COMMAND ----------

VALID_EVENTS = ["view", "cart", "remove_from_cart", "purchase"]

silver_df = (
    typed_df
    .filter(
        F.col("event_time").isNotNull()
        & F.col("user_id").isNotNull()
        & F.col("product_id").isNotNull()
    )
    .filter(F.col("event_type").isin(VALID_EVENTS))
    .filter(F.col("price") >= 0)
    .dropDuplicates(KEY_COLS)
    .withColumn("brand", F.coalesce(F.lower(F.trim("brand")), F.lit("unknown")))
    .withColumn(
        "category_main",
        F.coalesce(F.split("category_code", r"\.").getItem(0), F.lit("unknown")),
    )
    .withColumn("event_date", F.to_date("event_time"))
    .withColumn("event_month", F.date_format("event_time", "yyyy-MM"))
    .withColumn("_processed_at", F.current_timestamp())
)

(
    silver_df.write
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(SILVER_TABLE)
)

# COMMAND ----------

# MAGIC %md
# MAGIC ## 4. 정제 결과 검증

# COMMAND ----------

silver_count = spark.table(SILVER_TABLE).count()
removed = bronze_count - silver_count
print(f"Bronze {bronze_count:,}건 → Silver {silver_count:,}건 (제거 {removed:,}건, {removed / bronze_count:.2%})")

# COMMAND ----------

# MAGIC %sql
# MAGIC -- 이벤트 종류별 건수 (정제 후)
# MAGIC SELECT event_type, COUNT(*) AS cnt
# MAGIC FROM workspace.beauty_growth.silver_events
# MAGIC GROUP BY event_type
# MAGIC ORDER BY cnt DESC

# COMMAND ----------

# MAGIC %sql
# MAGIC -- 기간 · 사용자 수 확인
# MAGIC SELECT
# MAGIC   MIN(event_time) AS first_event,
# MAGIC   MAX(event_time) AS last_event,
# MAGIC   COUNT(DISTINCT user_id) AS users,
# MAGIC   COUNT(DISTINCT user_session) AS sessions,
# MAGIC   COUNT(DISTINCT product_id) AS products
# MAGIC FROM workspace.beauty_growth.silver_events
