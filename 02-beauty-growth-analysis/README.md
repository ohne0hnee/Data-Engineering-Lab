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
| <sub>**Silver**</sub> | <sub>(진행 예정)</sub> | <sub>타입 변환, 이상치 · 결측 처리</sub> |
| <sub>**Gold**</sub> | <sub>(진행 예정)</sub> | <sub>퍼널 · 코호트 · 재구매 마트</sub> |

<br>

## 📁 파일 구성

| <sub>파일</sub> | <sub>설명</sub> |
|:--|:--|
| <sub>`sql/00_setup.sql`</sub> | <sub>프로젝트 스키마(`beauty_growth`)와 원본 볼륨(`raw`) 생성</sub> |
| <sub>`notebooks/01_bronze_ingest.py`</sub> | <sub>볼륨의 CSV → `bronze_events` 적재 및 건수 확인</sub> |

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

## 🔄 진행 기록

- [x] 스키마 · 볼륨 생성, Bronze 적재
- [ ] Silver 정제
- [ ] Gold 마트
- [ ] Power BI 대시보드 및 인사이트 정리
