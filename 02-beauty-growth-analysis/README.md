# 💄 뷰티 커머스 그로스 분석

화장품 온라인 쇼핑몰의 사용자 행동 로그로 퍼널 · 코호트 · 재구매를 분석하는 개인 실습입니다.

<sub>데이터: [eCommerce Events History in Cosmetics Shop (Kaggle)](https://www.kaggle.com/datasets/mkechinov/ecommerce-events-history-in-cosmetics-shop) · 2019년 10~11월분 사용 · 원본 CSV는 저장소에 포함하지 않았습니다.</sub>

<br>

## 🛠 사용 기술

`Databricks (Free Edition)` `PySpark` `Spark SQL` `Unity Catalog Volume` `Power BI Desktop`

<br>

## 🏗 아키텍처

```
Kaggle CSV → Volume (raw) → Bronze → Silver → Gold → Power BI
```

| <sub>레이어</sub> | <sub>테이블</sub> | <sub>내용</sub> |
|:--|:--|:--|
| <sub>**Bronze**</sub> | <sub>`bronze_events`</sub> | <sub>원본 그대로 적재 + 적재 메타데이터(`_source_file`, `_ingested_at`)</sub> |
| <sub>**Silver**</sub> | <sub>`silver_events`</sub> | <sub>타입 변환, 이상치 · 결측 · 중복 처리, 분석용 파생 컬럼 추가</sub> |
| <sub>**Gold**</sub> | <sub>(진행 예정)</sub> | <sub>퍼널 · 코호트 · 재구매 마트</sub> |

<br>

## 📁 파일 구성

| <sub>파일</sub> | <sub>설명</sub> |
|:--|:--|
| <sub>`sql/00_setup.sql`</sub> | <sub>프로젝트 스키마(`beauty_growth`)와 원본 볼륨(`raw`) 생성</sub> |
| <sub>`notebooks/01_bronze_ingest.py`</sub> | <sub>볼륨의 CSV → `bronze_events` 적재 및 건수 확인</sub> |
| <sub>`notebooks/02_silver_clean.py`</sub> | <sub>품질 점검 → 정제 → `silver_events` 저장 및 검증</sub> |

<br>

## 📊 데이터 구조

<sub>한 행이 사용자 이벤트 하나입니다.</sub>

| <sub>컬럼</sub> | <sub>설명</sub> |
|:--|:--|
| <sub>`event_time`</sub> | <sub>이벤트 발생 시각 (UTC)</sub> |
| <sub>`event_type`</sub> | <sub>`view` · `cart` · `remove_from_cart` · `purchase`</sub> |
| <sub>`product_id` · `category_id` · `category_code` · `brand`</sub> | <sub>상품 정보</sub> |
| <sub>`price`</sub> | <sub>상품 가격</sub> |
| <sub>`user_id` · `user_session`</sub> | <sub>사용자 · 세션 식별자</sub> |

<br>

## 🎯 분석 목표

- **퍼널**: 조회 → 장바구니 → 구매 단계별 전환율과 이탈 지점
- **코호트**: 첫 구매월 기준 재방문 · 재구매 리텐션
- **재구매**: 재구매 고객 비율과 브랜드별 차이

<br>

## 📥 Bronze 적재 결과

<sub>2019년 10~11월 · 총 8,738,120건</sub>

| <sub>event_type</sub> | <sub>건수</sub> | <sub>비율</sub> |
|:--|--:|:--|
| <sub>`view`</sub> | <sub>3,938,296</sub> | <sub>-</sub> |
| <sub>`cart`</sub> | <sub>2,544,192</sub> | <sub>조회 대비 64.6%</sub> |
| <sub>`remove_from_cart`</sub> | <sub>1,687,591</sub> | <sub>장바구니 담기 대비 66.3%</sub> |
| <sub>`purchase`</sub> | <sub>568,041</sub> | <sub>장바구니 담기 대비 22.3%</sub> |

**초기 가설**
<br><sub>장바구니에 담은 뒤 구매로 이어지는 비율이 22.3%로 낮고, 담았다 빼는 비율이 66.3%로 높다 → 장바구니 → 구매 구간이 주요 이탈 지점일 가능성</sub>

**한계와 다음 확인 사항**
<br><sub>위 수치는 이벤트 건수 기준이라, 한 사용자가 같은 상품을 여러 번 조회하면 중복으로 집계된다. Silver · Gold 단계에서 사용자 · 세션 단위로 다시 집계해 가설을 검증한다.</sub>

<br>

## ⚠️ 정제하면서 발견한 문제

<sub>Bronze 8,738,120건 기준</sub>

**1. 같은 이벤트가 여러 번 기록됨**
<br><sub>시각 · 사용자 · 세션 · 상품 · 가격이 모두 같은 행이 459,848건 → 특히 `remove_from_cart`의 24.2%(408,762건)가 중복. 장바구니를 비울 때 같은 이벤트가 연달아 기록된 것으로 추정</sub>

**2. 카테고리 정보가 거의 비어 있음**
<br><sub>`category_code` 결측 98.4%(8,594,895건) → 카테고리명 기준 분석은 의미가 없어 `category_id`로 대체 필요</sub>

**3. 브랜드 결측이 많음**
<br><sub>`brand` 결측 41.7%(3,645,290건) → 행을 지우면 구매 이벤트도 함께 사라지므로 `unknown`으로 표시</sub>

**4. 음수 · 0원 가격**
<br><sub>음수 37건은 오류로 보고 제거, 0원 17,691건(0.2%)은 증정품 · 샘플일 수 있어 유지하고 매출 분석 시 따로 확인</sub>

**5. 세션 ID 결측**
<br><sub>`user_session` 결측 1,450건 → 사용자 단위 분석에는 쓸 수 있어 유지, 세션 단위 분석에서만 제외</sub>

<br>

## 🧹 정제 내용 (`02_silver_clean.py`)

| <sub>작업</sub> | <sub>방법</sub> |
|:--|:--|
| <sub>타입 변환</sub> | <sub>`event_time`의 ` UTC` 제거 후 timestamp, ID는 BIGINT, 가격은 DOUBLE. 변환 실패 시 오류 대신 NULL이 되도록 `try_` 함수 사용</sub> |
| <sub>필수값 · 이벤트 종류</sub> | <sub>시각 · 사용자 · 상품이 없는 행과 정의된 4종 외 이벤트 제외</sub> |
| <sub>가격 이상치</sub> | <sub>음수 가격 제외</sub> |
| <sub>중복 제거</sub> | <sub>기준 컬럼 6개가 모두 같은 행은 1건만 남김</sub> |
| <sub>결측 표시</sub> | <sub>브랜드는 소문자 · 공백 정리 후 결측을 `unknown`으로</sub> |
| <sub>파생 컬럼</sub> | <sub>`event_date` · `event_month`(코호트용), `category_main`</sub> |

<br>

## ✅ Silver 결과

- **8,738,120건 → 8,278,236건** (459,884건 · 5.3% 제거, 대부분 중복)
- 기간 2019-10-01 ~ 2019-11-30 · 사용자 **713,100명** · 세션 **1,814,075개** · 상품 **45,955개**

| <sub>event_type</sub> | <sub>정제 후</sub> | <sub>제거</sub> | <sub>비율 (정제 후)</sub> |
|:--|--:|--:|:--|
| <sub>`view`</sub> | <sub>3,938,043</sub> | <sub>253</sub> | <sub>-</sub> |
| <sub>`cart`</sub> | <sub>2,493,850</sub> | <sub>50,342</sub> | <sub>조회 대비 63.3%</sub> |
| <sub>`remove_from_cart`</sub> | <sub>1,278,829</sub> | <sub>408,762</sub> | <sub>장바구니 담기 대비 51.3% (정제 전 66.3%)</sub> |
| <sub>`purchase`</sub> | <sub>567,514</sub> | <sub>527</sub> | <sub>장바구니 담기 대비 22.8%</sub> |

**가설 수정**
<br><sub>Bronze에서 본 "담았다 빼는 비율 66.3%"는 중복 기록 때문에 부풀려진 값이었다(정제 후 51.3%). 장바구니 → 구매 전환율은 22.8%로 거의 그대로라, 이 구간이 이탈 지점이라는 가설은 유지하고 Gold에서 사용자 단위로 검증한다.</sub>

<br>

## 🔄 진행 기록

- [x] 스키마 · 볼륨 생성, Bronze 적재
- [x] Silver 정제
- [ ] Gold 마트
- [ ] Power BI 대시보드 및 인사이트 정리
