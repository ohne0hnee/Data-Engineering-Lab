-- 뷰티 커머스 그로스 분석 : 환경 설정
-- 프로젝트용 스키마와 원본 CSV를 둘 볼륨을 만든다.

CREATE SCHEMA IF NOT EXISTS workspace.beauty_growth;
CREATE VOLUME IF NOT EXISTS workspace.beauty_growth.raw;
