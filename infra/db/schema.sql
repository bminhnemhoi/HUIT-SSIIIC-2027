-- =============================================================================
-- [Tên dự án] — lược đồ CSDL cho giai đoạn THÍ ĐIỂM (ADR-0005)
-- PostgreSQL 17 + PostGIS 3 + pgvector (ảnh infra/db/Dockerfile; đã chạy 11/12/2026 với 17.12, PostGIS 3.7.0, pgvector 1.0.0)
--
-- Bản demo 12/12 chạy bộ nhớ trong (backend/src/cuunan/store/memory.py). File này là HỢP ĐỒNG
-- dữ liệu cho GĐ1/GĐ2, khớp với backend/src/cuunan/domain/ (Pydantic) và ERD mục 5.4 của bản mô tả.
--   * Enum dưới đây PHẢI khớp domain/enums.py — kiểm bởi backend/tests/test_schema_sql.py.
--   * Khóa chính dùng chuỗi do ứng dụng sinh ("inc-…", "plan-…") để khớp nhật ký và API.
--   * PII nằm ở schema riêng `pii`, chỉ vai trò cuunan_pii đọc được (Luật BVDLCN 91/2025).
--   * Nhật ký quyết định chỉ ghi thêm: trigger chặn UPDATE/DELETE/TRUNCATE (bất biến I7).
--   * Bảng checkpoint của LangGraph do langgraph-checkpoint-postgres tự tạo (PostgresSaver.setup()).
-- =============================================================================

CREATE EXTENSION IF NOT EXISTS postgis;
CREATE EXTENSION IF NOT EXISTS vector;
CREATE EXTENSION IF NOT EXISTS pgcrypto;  -- pgp_sym_encrypt cho SĐT trong schema pii

CREATE SCHEMA IF NOT EXISTS cuunan;
CREATE SCHEMA IF NOT EXISTS pii;
SET search_path = cuunan, public;

-- -----------------------------------------------------------------------------
-- 1. Enum (khớp domain/enums.py)
-- -----------------------------------------------------------------------------
CREATE TYPE channel AS ENUM ('zalo', 'sms', 'web', 'hotline', 'telegram', 'replay', 'ra_soat');
CREATE TYPE sender_kind AS ENUM ('nan_nhan', 'nguoi_than', 'tinh_nguyen', 'khong_ro');
CREATE TYPE hazard AS ENUM ('nuoc_dang', 'mac_ket', 'sat_lo', 'cap_cuu_y_te', 'thieu_nhu_yeu_pham', 'khac');
CREATE TYPE vulnerable AS ENUM ('tre_so_sinh', 'tre_em', 'nguoi_gia', 'thai_phu', 'khuyet_tat', 'benh_nen', 'nam_liet');
CREATE TYPE water_trend AS ENUM ('dang_len', 'dung', 'dang_rut', 'khong_ro');
CREATE TYPE location_resolution AS ENUM ('toa_do', 'so_nha', 'thon_to', 'xa', 'khong_ro');
CREATE TYPE priority AS ENUM ('P1', 'P2', 'P3', 'CHO_NGUOI_DUYET');
CREATE TYPE incident_state AS ENUM (
  'RECEIVED', 'NORMALISED', 'NEED_INFO', 'CLUSTERED', 'UNCONFIRMED', 'CONFIRMED', 'TRIAGED', 'REVIEW',
  'PROPOSED', 'ASSIGNED', 'EN_ROUTE', 'BLOCKED', 'ESCALATED', 'STALE', 'REJECTED', 'RESOLVED'
);
CREATE TYPE evidence_type AS ENUM (
  'bao_cao_doc_lap', 'vung_ngap', 'mua', 'goi_lai', 'nhat_quan_noi_tai', 'anh', 'doi_hien_truong', 'mau_thuan',
  'nguoi_tai_cho',
  'ho_so_ho'
);
CREATE TYPE callback_result AS ENUM ('xac_nhan', 'da_an_toan', 'chua_lien_lac_duoc', 'sai_thong_tin');
CREATE TYPE team_mode AS ENUM ('duong_bo', 'ca_no', 'di_bo');
CREATE TYPE team_status AS ENUM ('san_sang', 'dang_lam_nhiem_vu', 'nghi');
CREATE TYPE actor_kind AS ENUM ('human', 'system', 'model');
CREATE TYPE app_role AS ENUM ('truc_xa', 'chi_huy', 'doi_truong', 'quan_tri');
CREATE TYPE result_source AS ENUM ('live', 'cached', 'rules');
CREATE TYPE verdict AS ENUM ('CHO_PHEP', 'HOI_NGUOI', 'CHAN');
CREATE TYPE plan_status AS ENUM ('DE_XUAT', 'DA_DUYET', 'TU_CHOI', 'KHONG_CO_LENH');

-- -----------------------------------------------------------------------------
-- 2. Địa giới và lớp nguy cơ
-- -----------------------------------------------------------------------------
CREATE TABLE admin_unit (
  commune_code   text PRIMARY KEY,                 -- mã xã/phường sau 1/7/2025
  name_new       text NOT NULL,                    -- "Xã Hòa Thịnh"
  province_new   text NOT NULL,                    -- "Tỉnh Đắk Lắk"
  centroid       geography(Point, 4326),
  boundary       geometry(MultiPolygon, 4326),
  source         text NOT NULL,                    -- "vietnamadminunits 1.0.4"
  updated_at     timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX admin_unit_boundary_gix ON admin_unit USING gist (boundary);

CREATE TABLE admin_alias (                         -- tên CŨ người dân còn dùng → đơn vị MỚI
  alias_id       bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  alias_folded   text NOT NULL,                    -- dạng gấp: chữ thường, bỏ dấu
  commune_code   text NOT NULL REFERENCES admin_unit,
  old_ward       text,
  old_district   text,
  old_province   text,
  centroid_old   geography(Point, 4326),           -- tâm xã CŨ, sát người dân hơn tâm xã mới
  UNIQUE (alias_folded, commune_code)
);
CREATE INDEX admin_alias_folded_idx ON admin_alias (alias_folded);

CREATE TABLE hazard_snapshot (                     -- lớp vùng ngập/mưa/sạt lở dùng làm BẰNG CHỨNG
  snapshot_id    text PRIMARY KEY,                 -- = phiên bản lớp (FloodLayer.version)
  kind           text NOT NULL CHECK (kind IN ('vung_ngap', 'mua', 'sat_lo', 'duong_ngap')),
  source         text NOT NULL,                    -- "Copernicus EMSR…", "synthetic"
  synthetic      boolean NOT NULL DEFAULT true,
  valid_from     timestamptz NOT NULL,
  valid_to       timestamptz,
  geom           geometry(MultiPolygon, 4326) NOT NULL,
  properties     jsonb NOT NULL DEFAULT '{}'::jsonb
);
CREATE INDEX hazard_snapshot_geom_gix ON hazard_snapshot USING gist (geom);

-- -----------------------------------------------------------------------------
-- 3. Người dùng và đội
-- -----------------------------------------------------------------------------
CREATE TABLE app_user (
  user_id        text PRIMARY KEY,
  display_name   text NOT NULL,
  role           app_role NOT NULL,
  commune_code   text REFERENCES admin_unit,
  active         boolean NOT NULL DEFAULT true,
  created_at     timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE team (
  team_id        text PRIMARY KEY,
  name           text NOT NULL,
  mode           team_mode NOT NULL,
  capacity       int NOT NULL CHECK (capacity BETWEEN 1 AND 200),
  skills         text[] NOT NULL DEFAULT '{}',
  position       geography(Point, 4326) NOT NULL,
  status         team_status NOT NULL DEFAULT 'san_sang',
  synthetic      boolean NOT NULL DEFAULT true,
  updated_at     timestamptz NOT NULL DEFAULT now()
);

-- -----------------------------------------------------------------------------
-- 4. PII — tách riêng, mã hóa, có hạn xóa
-- -----------------------------------------------------------------------------
CREATE TABLE pii.contact (
  contact_ref    text PRIMARY KEY CHECK (contact_ref LIKE 'pii://contact/%'),
  phone_hash     char(16) NOT NULL UNIQUE,         -- sha256[:16] của SĐT chuẩn hóa (nlp/normalize.py)
  phone_enc      bytea NOT NULL,                   -- pgp_sym_encrypt(SĐT, khóa do ứng dụng giữ)
  created_at     timestamptz NOT NULL DEFAULT now(),
  purge_after    timestamptz NOT NULL              -- xóa khi hết mục đích (đóng sự vụ + thời hạn lưu)
);

CREATE TABLE pii.audio (                           -- F20: âm thanh tin thoại, tách khỏi nhật ký và bảng tin
  audio_ref      text PRIMARY KEY CHECK (audio_ref LIKE 'pii://audio/%'),
  sha256         char(64) NOT NULL,
  mime           text NOT NULL,
  duration_s     real NOT NULL,
  audio_enc      bytea,                            -- NULL sau khi purge; bản ghi còn để đối chiếu mã băm
  created_at     timestamptz NOT NULL DEFAULT now(),
  purge_after    timestamptz NOT NULL,
  purged_at      timestamptz
);

-- -----------------------------------------------------------------------------
-- 5. Sự vụ (tạo trước tin vì tin tham chiếu sự vụ)
-- -----------------------------------------------------------------------------
CREATE TABLE incident (
  incident_id         text PRIMARY KEY,
  ticket_code         text UNIQUE CHECK (ticket_code ~ '^[A-Z0-9]{6,10}$'),
  state               incident_state NOT NULL,
  point               geography(Point, 4326),
  location_resolution location_resolution NOT NULL DEFAULT 'khong_ro',
  location_confidence real NOT NULL DEFAULT 0 CHECK (location_confidence BETWEEN 0 AND 1),
  location            jsonb NOT NULL,              -- Location đầy đủ (tên cũ, Plus Code, …)
  commune_code        text REFERENCES admin_unit,
  people_count        int CHECK (people_count BETWEEN 1 AND 500),
  vulnerable          vulnerable[] NOT NULL DEFAULT '{}',
  hazards             hazard[] NOT NULL DEFAULT '{}',
  water_trend         water_trend NOT NULL DEFAULT 'khong_ro',
  -- tin chia sẻ lại không tính là nguồn độc lập (AC-F10-11): sự vụ chỉ có tin chia sẻ lại có 0 nguồn
  independent_sources int NOT NULL DEFAULT 1 CHECK (independent_sources >= 0),
  credibility         real NOT NULL DEFAULT 0 CHECK (credibility BETWEEN 0 AND 1),
  current_priority    priority,                    -- bản sao quyết định triage mới nhất, để lọc hàng đợi
  assigned_team_id    text REFERENCES team,
  first_reported_at   timestamptz NOT NULL,
  last_update_at      timestamptz NOT NULL,
  last_confirmed_at   timestamptz,
  -- F09: cờ "có thể trùng" (danh sách DuplicateCandidate, hai chiều), sự vụ gốc khi tin được tách ra và sự vụ giữ
  -- lại khi sự vụ này bị người gộp tay vào đó (F13 data-model)
  possible_duplicates jsonb NOT NULL DEFAULT '[]',
  split_from          text REFERENCES incident,
  merged_into         text REFERENCES incident,
  CONSTRAINT incident_not_split_from_itself CHECK (split_from IS NULL OR split_from <> incident_id),
  CONSTRAINT incident_not_merged_into_itself CHECK (merged_into IS NULL OR merged_into <> incident_id),
  -- Location validator: không rõ vị trí thì không được có tọa độ
  CONSTRAINT incident_unknown_has_no_point CHECK (location_resolution <> 'khong_ro' OR point IS NULL),
  -- I1 (phần dữ liệu): đã giao/đang đi thì phải có đội
  CONSTRAINT incident_assigned_has_team CHECK (state NOT IN ('ASSIGNED', 'EN_ROUTE') OR assigned_team_id IS NOT NULL)
);
CREATE INDEX incident_point_gix ON incident USING gist (point);
CREATE INDEX incident_queue_idx ON incident (current_priority, first_reported_at) WHERE state NOT IN ('RESOLVED', 'REJECTED');
CREATE INDEX incident_state_idx ON incident (state);

-- -----------------------------------------------------------------------------
-- 6. Tiếp nhận
-- -----------------------------------------------------------------------------
CREATE TABLE reporter (
  reporter_id    text PRIMARY KEY,
  contact_ref    text UNIQUE REFERENCES pii.contact,
  trust_history  smallint NOT NULL DEFAULT 0,      -- số lần tin trước được xác nhận (+) / sai (−)
  created_at     timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE report (                              -- RawMessage + ExtractedRequest
  report_id             text PRIMARY KEY,          -- "msg-…"
  channel               channel NOT NULL,
  sender_kind           sender_kind NOT NULL DEFAULT 'khong_ro',
  reporter_id           text REFERENCES reporter,
  received_at           timestamptz NOT NULL,
  text_redacted         text NOT NULL,             -- SĐT đã thay bằng [SĐT]; bản gốc chỉ ở pii
  source_ref            text,                      -- mã tin trong kịch bản phát lại
  reported_location     jsonb,                     -- ReportedLocation người dân tự gửi (ghim/thiết bị), F01 T053
  extracted             jsonb,                     -- ExtractedRequest đã qua Pydantic + validator
  transcript            jsonb,                     -- F20: CHỈ bản phiên âm đã che số (như text_redacted); bản thô không lưu, không chứa khóa âm thanh
  extraction_confidence real CHECK (extraction_confidence BETWEEN 0 AND 1),
  extraction_source     result_source,             -- live | cached | rules (bất biến 7: hiện trên UI)
  model_version         text,
  says_already_safe     boolean NOT NULL DEFAULT false,
  partly_safe           boolean NOT NULL DEFAULT false,  -- "đã an toàn" nhưng vế sau "nhưng" còn nguy hiểm
  asks_for_help         boolean NOT NULL DEFAULT false,  -- lời kêu cứu: không bao giờ tự xếp P2/P3
  contact_lost          boolean NOT NULL DEFAULT false,
  is_reshare            boolean NOT NULL DEFAULT false,
  embedding             vector(1024),              -- bge-m3 (GĐ1) cho gộp trùng ngữ nghĩa
  incident_id           text REFERENCES incident,
  merge_score           real,                      -- điểm gộp và lý do để người trực tách lại
  merge_reasons         text[],
  CONSTRAINT report_extraction_labelled CHECK (extracted IS NULL OR extraction_source IS NOT NULL)
);
CREATE INDEX report_incident_idx ON report (incident_id);
CREATE INDEX report_received_idx ON report (received_at);
CREATE INDEX report_embedding_hnsw ON report USING hnsw (embedding vector_cosine_ops);

-- F05 GĐ1: tin gốc ở report; cổng lưu report, dòng chờ và biên nhận trong cùng giao dịch.
CREATE TABLE intake_inbox (
  msg_id             text PRIMARY KEY REFERENCES report (report_id),
  received_at        timestamptz NOT NULL,
  seq                bigint GENERATED ALWAYS AS IDENTITY UNIQUE, -- phân xử khi giờ nhận bằng nhau
  process_rank       smallint NOT NULL DEFAULT 0 CHECK (process_rank IN (0, 1)),
  reported_location  jsonb,                         -- tọa độ thiết bị/ghim trước bước trích xuất
  claimed_at         timestamptz,
  processed_at       timestamptz,
  attempts           int NOT NULL DEFAULT 0 CHECK (attempts >= 0),
  last_error         text,                          -- loại lỗi đã che dữ liệu nhạy cảm
  CONSTRAINT intake_inbox_reported_location_valid CHECK (
    reported_location IS NULL OR (
      jsonb_typeof(reported_location) = 'object'
      AND reported_location ?& ARRAY['lat', 'lon', 'source']
      AND reported_location - ARRAY['lat', 'lon', 'accuracy_m', 'source'] = '{}'::jsonb
      AND jsonb_typeof(reported_location->'lat') = 'number'
      AND (reported_location->>'lat')::numeric BETWEEN -90 AND 90
      AND jsonb_typeof(reported_location->'lon') = 'number'
      AND (reported_location->>'lon')::numeric BETWEEN -180 AND 180
      AND jsonb_typeof(reported_location->'source') = 'string'
      AND reported_location->>'source' IN ('pin', 'device')
      AND (
        reported_location->>'accuracy_m' IS NULL
        OR (
          jsonb_typeof(reported_location->'accuracy_m') = 'number'
          AND (reported_location->>'accuracy_m')::numeric > 0
        )
      )
    )
  )
);
-- Lấy tin chưa xử lý theo thứ tự này bằng FOR UPDATE SKIP LOCKED.
CREATE INDEX intake_inbox_pending_idx ON intake_inbox (process_rank, received_at, seq) WHERE processed_at IS NULL;

CREATE TABLE intake_receipt (
  ticket_code  text PRIMARY KEY CHECK (ticket_code ~ '^[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6}$'),
  msg_id       text NOT NULL UNIQUE REFERENCES report (report_id),
  issued_at    timestamptz NOT NULL,
  incident_id  text REFERENCES incident (incident_id),
  is_primary   boolean NOT NULL DEFAULT false,
  CONSTRAINT intake_receipt_primary_has_incident CHECK (NOT is_primary OR incident_id IS NOT NULL)
);
CREATE UNIQUE INDEX intake_receipt_primary_idx ON intake_receipt (incident_id) WHERE is_primary;

CREATE TABLE intake_idempotency (
  channel              channel NOT NULL,
  idem_key             text NOT NULL,
  msg_id               text NOT NULL REFERENCES report (report_id),
  request_fingerprint  text NOT NULL CHECK (request_fingerprint ~ '^[0-9a-f]{64}$'), -- SHA-256, không lưu nội dung gốc
  created_at           timestamptz NOT NULL DEFAULT now(), -- mốc dọn khóa sau 7 ngày
  first_seen_at        timestamptz GENERATED ALWAYS AS (created_at) STORED,
  PRIMARY KEY (channel, idem_key)
);
CREATE INDEX intake_idempotency_created_idx ON intake_idempotency (created_at);

CREATE TABLE channel_cursor (
  channel         channel PRIMARY KEY,
  last_update_id  text NOT NULL,
  updated_at      timestamptz NOT NULL DEFAULT now()
);

CREATE TABLE media (
  media_id       text PRIMARY KEY,
  report_id      text NOT NULL REFERENCES report,
  kind           text NOT NULL CHECK (kind IN ('anh', 'am_thanh', 'video')),
  uri            text NOT NULL,
  sha256         char(64) NOT NULL,
  exif_stripped  boolean NOT NULL DEFAULT false,   -- bỏ EXIF/GPS trước khi lưu hoặc gửi đi
  created_at     timestamptz NOT NULL DEFAULT now(),
  -- F21 GĐ1 (data-model mục 2, mục 9). phash: dấu vân tay 64 bit, lưu theo bù hai (ứng dụng đổi số không dấu
  -- 0 … 2^64−1 sang bigint và ngược lại). geo_ref: chỉ khóa tới kho dữ liệu cá nhân, không bao giờ là tọa độ thô.
  phash          bigint,
  captured_at    timestamptz,
  geo_ref        text CHECK (geo_ref IS NULL OR geo_ref LIKE 'pii://geo/%'),
  position       smallint CHECK (position BETWEEN 0 AND 9)
);
CREATE INDEX media_sha256_idx ON media (sha256);   -- chống trùng tệp và tìm ảnh đăng lại

-- -----------------------------------------------------------------------------
-- 7. Bằng chứng và quyết định triage
-- -----------------------------------------------------------------------------
CREATE TABLE evidence (
  evidence_id      text PRIMARY KEY,
  incident_id      text NOT NULL REFERENCES incident,
  type             evidence_type NOT NULL,
  detail           text NOT NULL,
  source           text NOT NULL,
  at               timestamptz NOT NULL,
  callback_result  callback_result,
  weight           real NOT NULL DEFAULT 0 CHECK (weight BETWEEN -1 AND 1),
  actor_id         text,
  superseded_by    text,  -- F10 GĐ1: bằng chứng vùng ngập đã thay khi vị trí đổi; giữ để truy vết, trọng số 0
  CONSTRAINT evidence_callback_iff_result CHECK ((type = 'goi_lai') = (callback_result IS NOT NULL)),
  CONSTRAINT evidence_superseded_no_weight CHECK (superseded_by IS NULL OR weight = 0)
);

-- Bản quan sát của mô hình đọc ảnh CỤC BỘ (F21 data-model mục 3, 4). Không có nguồn rules: quy tắc không "nhìn" ảnh.
-- Mỗi quan sát sinh đúng một bằng chứng loại anh, trọng số 0.
CREATE TABLE image_observation (
  media_id           text PRIMARY KEY REFERENCES media,
  evidence_id        text NOT NULL UNIQUE REFERENCES evidence,
  water_level        text NOT NULL CHECK (water_level IN ('khong_thay_nuoc', 'duoi_dau_goi', 'ngang_hong',
                       'ngang_nguc_tro_len', 'ngap_toi_mai', 'khong_ro')),
  people_visible     smallint CHECK (people_visible BETWEEN 0 AND 50),   -- NULL: không rõ
  on_roof            text NOT NULL CHECK (on_roof IN ('co', 'khong', 'khong_ro')),
  boat_visible       text NOT NULL CHECK (boat_visible IN ('co', 'khong', 'khong_ro')),
  structural_damage  text NOT NULL CHECK (structural_damage IN ('co', 'khong', 'khong_ro')),
  repost_signs       text[] NOT NULL DEFAULT '{}' CHECK (
                       cardinality(repost_signs) <= 5
                       AND repost_signs <@ ARRAY['khung_chup_man_hinh', 'chu_chen', 'bieu_trung_chen',
                         'vien_hoac_ghep_anh', 'dau_thoi_gian_chen']::text[]),
  scene_vi           text NOT NULL CHECK (char_length(scene_vi) BETWEEN 1 AND 300),
  confidence         real NOT NULL CHECK (confidence BETWEEN 0 AND 1),
  source             result_source NOT NULL CHECK (source <> 'rules'),
  model_version      text NOT NULL,
  prompt_version     text NOT NULL,
  described_at       timestamptz NOT NULL,
  -- "không thấy người" mà lại "có người trên mái" là đầu ra tự mâu thuẫn (validator VisionFields)
  CONSTRAINT image_observation_roof_needs_people CHECK (NOT (people_visible = 0 AND on_roof = 'co'))
);

-- Cờ ảnh cần người xem (F21 data-model mục 5). Không có cột mức, điểm khẩn cấp, trạng thái sự vụ hay C (FR-016).
CREATE TABLE image_flag (
  flag_id              text PRIMARY KEY,
  media_id             text NOT NULL REFERENCES media,
  incident_id          text NOT NULL REFERENCES incident,
  kind                 text NOT NULL CHECK (kind IN ('co_the_dang_lai', 'trung_anh_su_vu_khac', 'anh_chup_truoc_su_vu',
                         'khong_khop_loi_ke', 'anh_cung_tin_khong_khop', 'dau_hieu_tinh_mang_trong_anh',
                         'chua_mo_ta_duoc', 'dinh_dang_khong_doc_duoc', 'anh_vuot_co')),
  reason_vi            text NOT NULL CHECK (char_length(reason_vi) BETWEEN 1 AND 300),
  origin               result_source NOT NULL,   -- rules cho cờ tất định; live/cached cho dấu đăng lại do mô hình thấy
  related_incident_id  text REFERENCES incident,
  hamming              smallint CHECK (hamming BETWEEN 0 AND 64),
  created_at           timestamptz NOT NULL DEFAULT now(),
  status               text NOT NULL DEFAULT 'mo' CHECK (status IN ('mo', 'da_ket_luan')),
  conclusion           text CHECK (conclusion IN ('dung_hien_truong', 'anh_cu_hoac_noi_khac', 'khong_ket_luan_duoc')),
  note                 text CHECK (char_length(note) <= 500),   -- đã che số điện thoại trước khi lưu
  reviewed_by          text,
  reviewed_role        app_role CHECK (reviewed_role IN ('truc_xa', 'chi_huy')),
  CONSTRAINT image_flag_conclusion_iff_closed CHECK ((status = 'da_ket_luan') = (conclusion IS NOT NULL)),
  CONSTRAINT image_flag_closed_needs_reviewer CHECK (
    status <> 'da_ket_luan' OR (reviewed_by IS NOT NULL AND reviewed_role IS NOT NULL)),
  CONSTRAINT image_flag_duplicate_names_incident CHECK (
    kind <> 'trung_anh_su_vu_khac' OR related_incident_id IS NOT NULL)
);
CREATE INDEX image_flag_open_idx ON image_flag (status, kind, created_at);
CREATE INDEX evidence_incident_idx ON evidence (incident_id);

CREATE TABLE triage_decision (
  decision_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  incident_id      text NOT NULL REFERENCES incident,
  urgency          real NOT NULL CHECK (urgency BETWEEN 0 AND 100),
  credibility      real NOT NULL CHECK (credibility BETWEEN 0 AND 1),
  actionability    real NOT NULL CHECK (actionability BETWEEN 0 AND 1),
  criteria         jsonb NOT NULL,
  category         priority NOT NULL,
  abstained        boolean NOT NULL,
  rule_hits        text[] NOT NULL DEFAULT '{}',
  rationale_vi     text NOT NULL CHECK (length(rationale_vi) <= 800),
  evidence_ids     text[] NOT NULL CHECK (cardinality(evidence_ids) >= 1),
  decided_by       actor_kind NOT NULL DEFAULT 'system',
  decider_id       text,
  override_reason  text,
  ruleset_version  text NOT NULL,
  model_version    text NOT NULL,
  created_at       timestamptz NOT NULL DEFAULT now(),
  -- Từ chối tự quyết ⇒ chờ người duyệt
  CONSTRAINT triage_abstain_means_review CHECK (NOT abstained OR category = 'CHO_NGUOI_DUYET'),
  -- Con người quyết thì phải có lý do (I3: ghi đè có lý do, có người)
  CONSTRAINT triage_human_needs_reason CHECK (decided_by <> 'human' OR (override_reason IS NOT NULL AND decider_id IS NOT NULL)),
  -- Hệ thống xếp P1 thì phải có quy tắc tính mạng R_TINH_MANG_*
  CONSTRAINT triage_system_p1_has_life_rule CHECK (
    decided_by = 'human' OR category <> 'P1' OR array_to_string(rule_hits, ',') LIKE '%R_TINH_MANG_%'
  )
);
CREATE INDEX triage_decision_incident_idx ON triage_decision (incident_id, created_at DESC);

-- -----------------------------------------------------------------------------
-- 8. Điều động (đề xuất → người duyệt → giao)
-- -----------------------------------------------------------------------------
CREATE TABLE dispatch_plan (
  plan_id            text PRIMARY KEY,
  solver             text NOT NULL CHECK (solver IN ('vroom', 'greedy')),
  solver_version     text NOT NULL,
  objective          text NOT NULL DEFAULT 'thoi_gian_co_trong_so_uu_tien',
  closures_snapshot  text NOT NULL DEFAULT 'none',
  status             plan_status NOT NULL DEFAULT 'DE_XUAT',
  approver_id        text REFERENCES app_user,
  unassigned         text[] NOT NULL DEFAULT '{}',
  created_at         timestamptz NOT NULL,
  decided_at         timestamptz,
  -- KHONG_CO_LENH (hợp đồng C7): không có lệnh nào nên không có người duyệt; là trạng thái kết thúc
  CONSTRAINT plan_decided_has_approver CHECK (
    status IN ('DE_XUAT', 'KHONG_CO_LENH') OR (approver_id IS NOT NULL AND decided_at IS NOT NULL)
  )
);

CREATE TABLE assignment (
  assignment_id  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  plan_id        text NOT NULL REFERENCES dispatch_plan,
  incident_id    text NOT NULL REFERENCES incident,
  team_id        text NOT NULL REFERENCES team,
  mode           team_mode NOT NULL,
  eta_minutes    real NOT NULL CHECK (eta_minutes > 0),
  route_ref      text,                             -- GeoJSON lộ trình (GĐ1: tránh đa giác ngập)
  approved       boolean NOT NULL DEFAULT false,
  UNIQUE (plan_id, incident_id)
);

CREATE TABLE status_update (                       -- phản hồi từ đội hiện trường
  update_id      bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  assignment_id  bigint NOT NULL REFERENCES assignment,
  kind           text NOT NULL CHECK (kind IN ('nhan', 'da_an_toan', 'khong_tiep_can')),
  actor_id       text NOT NULL,
  note           text,
  at             timestamptz NOT NULL DEFAULT now()
);

-- I1 phòng thủ nhiều lớp: chỉ chuyển sang ASSIGNED khi có phân công ĐÃ DUYỆT trong kế hoạch DA_DUYET
CREATE FUNCTION enforce_assignment_approved() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
  IF NEW.state = 'ASSIGNED' AND OLD.state IS DISTINCT FROM 'ASSIGNED' THEN
    IF NOT EXISTS (
      SELECT 1 FROM assignment a JOIN dispatch_plan p USING (plan_id)
      WHERE a.incident_id = NEW.incident_id AND a.approved AND p.status = 'DA_DUYET'
        AND a.team_id = NEW.assigned_team_id
    ) THEN
      RAISE EXCEPTION 'I1: sự vụ % chỉ được giao khi người chỉ huy đã duyệt phương án', NEW.incident_id;
    END IF;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER incident_assignment_approved BEFORE UPDATE OF state ON incident
  FOR EACH ROW EXECUTE FUNCTION enforce_assignment_approved();

-- -----------------------------------------------------------------------------
-- 9. Phản hồi người dân (chỉ theo mẫu đã duyệt, đã qua policy)
-- -----------------------------------------------------------------------------
CREATE TABLE notification (
  notification_id  bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  incident_id      text NOT NULL REFERENCES incident,
  ticket_code      text NOT NULL,
  contact_ref      text REFERENCES pii.contact,
  channel          channel NOT NULL,
  template_id      text NOT NULL,
  body_vi          text NOT NULL CHECK (length(body_vi) <= 500),
  automated        boolean NOT NULL DEFAULT true CHECK (automated),  -- Luật AI: tin máy soạn ghi rõ là tự động
  policy_verdict   verdict NOT NULL CHECK (policy_verdict = 'CHO_PHEP'),
  created_at       timestamptz NOT NULL DEFAULT now(),
  delivery_status  text NOT NULL DEFAULT 'cho_gui' CHECK (delivery_status IN ('cho_gui', 'da_gui', 'loi'))
);

-- Hàng đợi tin ra của F16 GĐ1 (specs/016-citizen-feedback/data-model.md mục 3, contracts/outbound-queue.md), dùng lúc
-- chạy bởi backend/src/cuunan/comms/pg_outbound.py. Tiến trình gửi giữ dòng bằng FOR UPDATE SKIP LOCKED và claimed_at;
-- dòng "dang_gui" quá hạn giữ thì tiến trình khác lấy lại. Cột item là bản đầy đủ của dòng (OutboundItem), các cột
-- khác để lọc. Không khóa ngoại tới incident hay pii.contact: kho sự vụ và kho số điện thoại lúc chạy còn ở SQLite,
-- tin chỉ mang khóa liên lạc, không số thô. Ứng dụng không có quyền xóa dòng (xem phần quyền cuối tệp).
CREATE TABLE citizen_outbox (
  seq              bigint GENERATED ALWAYS AS IDENTITY UNIQUE,         -- thứ tự vào hàng
  item_id          text PRIMARY KEY,
  idempotency_key  text NOT NULL UNIQUE,                               -- sha256(liên hệ | sự vụ | mẫu | lần chuyển)
  incident_id      text,
  contact_ref      text,
  channel          channel NOT NULL,                                   -- đổi sang 'sms' khi rơi về SMS
  template_id      text NOT NULL CHECK (template_id ~ '^[A-Z][A-Z0-9_]*$'),
  template_version integer CHECK (template_version >= 1),
  body_vi          text NOT NULL CHECK (length(body_vi) <= 500),
  status           text NOT NULL CHECK (status IN ('cho_gui', 'dang_gui', 'da_gui', 'chua_gui_duoc', 'da_thay')),
  attempts         smallint NOT NULL DEFAULT 0 CHECK (attempts BETWEEN 0 AND 5),
  next_attempt_at  timestamptz NOT NULL,
  claimed_at       timestamptz,                                        -- giờ một tiến trình gửi giữ dòng
  fallback_used    boolean NOT NULL DEFAULT false,
  simulated        boolean NOT NULL DEFAULT false,                     -- bàn trực hiện nhãn "mô phỏng"
  item             jsonb NOT NULL
);
CREATE INDEX citizen_outbox_due ON citizen_outbox (status, next_attempt_at);

-- -----------------------------------------------------------------------------
-- 9b. Điểm danh an toàn (F32, specs/032-safety-check-in/data-model.md mục 3). Lúc chạy dùng kho SQLite của
--     backend/src/cuunan/store/sqlite.py; các bảng này là hợp đồng lưu trữ khi F27 bật Postgres. Không cột nào chứa số
--     điện thoại thô, tên người hay nguyên văn câu trả lời; mã hộ trỏ về sổ hộ của F38 (bảng hộ thêm cùng đợt với F38).
-- -----------------------------------------------------------------------------
CREATE TABLE checkin_round (
  round_id           text PRIMARY KEY CHECK (round_id ~ '^DD[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6}$'),
  commune_code       text NOT NULL CHECK (length(commune_code) BETWEEN 1 AND 16),
  area               jsonb NOT NULL,                -- AreaSpec: đa giác [[kinh, vĩ], ...] hoặc danh sách thôn
  event_kind         text NOT NULL CHECK (event_kind IN ('mua_lu', 'bao', 'sat_lo', 'trieu_cuong', 'ngap')),
  template_id        text NOT NULL,
  template_version   text NOT NULL,
  deadline_minutes   smallint NOT NULL CHECK (deadline_minutes IN (30, 60, 120)),
  created_by         text NOT NULL,
  approved_by        text,
  approved_role      app_role,
  state              text NOT NULL CHECK (state IN ('nhap', 'da_duyet', 'dang_cho', 'da_dong', 'da_huy')),
  created_at         timestamptz NOT NULL,
  approved_at        timestamptz,
  first_delivered_at timestamptz,
  closed_at          timestamptz,
  close_reason       text CHECK (close_reason IN ('het_han', 'chi_huy_dong')),
  simulated          boolean NOT NULL,
  approval_hash      char(64),
  close_hash         char(64),
  -- POL-012 ở tầng lưu trữ: đợt đã duyệt luôn có người duyệt vai chỉ huy (AC-F32-01). CHECK cho qua kết quả NULL, nên
  -- mọi vế phải ra đúng hoặc sai kể cả khi cột trống: "approved_role = 'chi_huy'" với vai trống sẽ lọt.
  CHECK (state NOT IN ('da_duyet', 'dang_cho', 'da_dong')
         OR (coalesce(approved_by, '') <> '' AND approved_role IS NOT DISTINCT FROM 'chi_huy'
             AND approved_at IS NOT NULL)),
  CHECK (state <> 'dang_cho' OR first_delivered_at IS NOT NULL),
  CHECK ((state = 'da_dong') = (close_reason IS NOT NULL)),
  CHECK (state <> 'da_dong' OR closed_at IS NOT NULL)
);
CREATE INDEX checkin_round_commune_state ON checkin_round (commune_code, state);

CREATE TABLE checkin_target (
  round_id       text NOT NULL REFERENCES checkin_round,
  household_id   text NOT NULL,
  contact_ref    text NOT NULL,                     -- khóa liên lạc của sổ hộ, không phải số thô
  send_status    text NOT NULL DEFAULT 'cho_gui'
                 CHECK (send_status IN ('cho_gui', 'da_gui', 'chua_gui_duoc', 'da_huy')),
  delivered_at   timestamptz,
  result         text NOT NULL DEFAULT 'chua_tra_loi'
                 CHECK (result IN ('chua_tra_loi', 'on', 'can_giup', 'da_so_tan', 'tra_loi_khac')),
  replied_at     timestamptz,
  late           boolean NOT NULL DEFAULT false,
  msg_id         text,
  PRIMARY KEY (round_id, household_id)
);
CREATE INDEX checkin_target_contact ON checkin_target (contact_ref);

CREATE TABLE checkin_reply (
  reply_id       text PRIMARY KEY,
  round_id       text NOT NULL REFERENCES checkin_round,
  household_id   text NOT NULL,
  result         text NOT NULL CHECK (result IN ('on', 'can_giup', 'da_so_tan', 'tra_loi_khac')),
  channel        channel NOT NULL,
  at             timestamptz NOT NULL,
  late           boolean NOT NULL,
  simulated      boolean NOT NULL,
  msg_id         text,                              -- tin của cổng ("Cần giúp", câu khác); nguyên văn ở bảng report
  FOREIGN KEY (round_id, household_id) REFERENCES checkin_target
);
CREATE INDEX checkin_reply_round_household_at ON checkin_reply (round_id, household_id, at);

CREATE TABLE checkin_outbox (                     -- hàng đợi tin của đợt; khóa chống gửi trùng của R-03
  key            char(64) PRIMARY KEY,              -- sha256(liên hệ | đợt | mẫu | 0)
  round_id       text NOT NULL REFERENCES checkin_round,
  household_id   text NOT NULL,
  message        jsonb NOT NULL,                    -- CheckInMessage: hai dạng của tin, khóa liên lạc, không số thô
  status         text NOT NULL DEFAULT 'cho_gui' CHECK (status IN ('cho_gui', 'da_gui', 'chua_gui_duoc', 'da_huy')),
  simulated      boolean NOT NULL,
  attempts       smallint NOT NULL DEFAULT 0 CHECK (attempts >= 0),
  delivered_at   timestamptz,
  FOREIGN KEY (round_id, household_id) REFERENCES checkin_target
);
CREATE INDEX checkin_outbox_pending ON checkin_outbox (status) WHERE status = 'cho_gui';

CREATE TABLE checkin_message_link (               -- R-05: tin của cổng sinh từ câu trả lời điểm danh
  msg_id         text PRIMARY KEY,
  household_id   text NOT NULL,
  round_id       text NOT NULL REFERENCES checkin_round,
  incident_id    text
);

-- Hệ thống vừa hỏi ai câu gì (F16 mục 3, hai cột kind và round_id của F32 R-04): câu trả lời ngắn thuộc câu hỏi gần nhất
-- của liên hệ. Mỗi liên hệ một dòng cho mỗi mã phiếu, mỗi đợt; hỏi lại thì cập nhật sent_at. Lúc chạy, bộ định tuyến
-- comms/replies.py còn giữ các lần hỏi trong phiên. Không khóa ngoại tới incident, cùng lý do với citizen_outbox.
CREATE TABLE reply_prompt (
  prompt_id    bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
  kind         text NOT NULL CHECK (kind IN ('su_vu', 'diem_danh')),
  contact_ref  text NOT NULL,                       -- khóa liên lạc, không phải số thô
  incident_id  text,
  ticket_code  text CHECK (ticket_code ~ '^[ABCDEFGHJKLMNPQRSTUVWXYZ23456789]{6}$'),
  round_id     text REFERENCES checkin_round,
  template_id  text NOT NULL CHECK (template_id ~ '^[A-Z][A-Z0-9_]*$'),
  sent_at      timestamptz NOT NULL,
  CONSTRAINT reply_prompt_ticket UNIQUE (contact_ref, ticket_code),
  CONSTRAINT reply_prompt_round UNIQUE (contact_ref, round_id),
  -- Đúng một chủ: sự vụ (kèm mã phiếu) hoặc đợt điểm danh
  CONSTRAINT reply_prompt_owner CHECK (
    (kind = 'su_vu' AND incident_id IS NOT NULL AND ticket_code IS NOT NULL AND round_id IS NULL)
    OR (kind = 'diem_danh' AND round_id IS NOT NULL AND incident_id IS NULL AND ticket_code IS NULL)
  )
);
CREATE INDEX reply_prompt_contact_sent ON reply_prompt (contact_ref, sent_at);

-- -----------------------------------------------------------------------------
-- 9c. Danh sách theo dõi mô phỏng của sa bàn nước dâng (F40, specs/040-flood-sandbox-3d/data-model.md mục 3). Lúc chạy dùng
--     kho SQLite của backend/src/cuunan/store/sqlite.py; bảng này là hợp đồng lưu trữ khi F27 bật Postgres. Không tọa độ,
--     không tên, không số điện thoại; mã hộ trỏ về sổ hộ của F38.
-- -----------------------------------------------------------------------------
CREATE TABLE sandbox_watch (
  watch_id             text PRIMARY KEY,
  commune_code         text NOT NULL,               -- mã xã của tài khoản đã chốt; 'tat_ca' khi không giới hạn xã
  stage_abs_cm         integer NOT NULL CHECK (stage_abs_cm >= 0 AND stage_abs_cm % 10 = 0),
  delta_cm_at_creation integer NOT NULL,
  dataset_version      text NOT NULL,
  household_ids        text[] NOT NULL CHECK (cardinality(household_ids) > 0),
  created_by           text NOT NULL,
  created_at           timestamptz NOT NULL,
  active               boolean NOT NULL,
  ended_reason         text CHECK (ended_reason IN ('bi_thay', 'bi_xoa', 'dong_dot')),
  ended_at             timestamptz,
  CHECK (active = (ended_reason IS NULL) AND active = (ended_at IS NULL))
);
CREATE UNIQUE INDEX sandbox_watch_one_active ON sandbox_watch (commune_code) WHERE active;

-- -----------------------------------------------------------------------------
-- 10. Nhật ký quyết định — chỉ ghi thêm, băm nối chuỗi (ledger/ledger.py)
-- -----------------------------------------------------------------------------
CREATE TABLE audit_log (
  seq              bigint PRIMARY KEY CHECK (seq >= 0),
  at               timestamptz NOT NULL,
  actor_kind       actor_kind NOT NULL,
  actor_id         text NOT NULL,
  action           text NOT NULL,                  -- "STATE:A->B", "POLICY:CHAN", "PRIORITY_OVERRIDE", …
  incident_id      text,                           -- không FK: nhật ký phải sống lâu hơn dữ liệu nghiệp vụ
  payload          jsonb NOT NULL DEFAULT '{}'::jsonb,
  ruleset_version  text NOT NULL,
  model_version    text,
  approver_id      text,                           -- người chịu trách nhiệm quyết định (F02 D5)
  inputs_hash      text,                           -- SHA-256 của đầu vào quyết định (F02 D4)
  idempotency_key  text UNIQUE,                    -- khóa chống lặp của nút chạy lại được (F02 D12)
  prev_hash        char(64) NOT NULL,
  hash             char(64) NOT NULL UNIQUE,
  -- Bản ghi đúng như đã băm (JSON của DecisionLogEntry), nguồn để kiểm chứng như kho SQLite (F02 T043): cột thời gian
  -- timestamptz đọc lại theo múi giờ của phiên nên không tái dựng đúng chuỗi đã băm; các cột trên chỉ để truy vấn.
  entry_json       text NOT NULL,
  CONSTRAINT audit_genesis CHECK (seq > 0 OR prev_hash = repeat('0', 64))
);
CREATE INDEX audit_log_incident_idx ON audit_log (incident_id, seq);

CREATE FUNCTION audit_log_append_only() RETURNS trigger LANGUAGE plpgsql
  SET search_path = pg_catalog, public AS $$
BEGIN
  RAISE EXCEPTION 'audit_log chỉ ghi thêm (bất biến I7): không được % ', TG_OP;
END $$;
CREATE TRIGGER audit_log_no_update BEFORE UPDATE OR DELETE ON audit_log
  FOR EACH ROW EXECUTE FUNCTION audit_log_append_only();
CREATE TRIGGER audit_log_no_truncate BEFORE TRUNCATE ON audit_log
  FOR EACH STATEMENT EXECUTE FUNCTION audit_log_append_only();

-- Nối chuỗi: dòng mới phải nối đúng dòng trước (băm SHA-256 do ứng dụng tính trên JSON chuẩn hóa;
-- DecisionLedger.verify() kiểm lại toàn chuỗi).
-- F02 D11 (T042): khóa tư vấn theo giao dịch thay cho SELECT … FOR UPDATE. FOR UPDATE cần quyền UPDATE mà cuunan_app
-- không có (mục 12), và không khóa được gì khi bảng còn rỗng. Khóa tư vấn xếp hàng mọi lần ghi tới khi giao dịch đang ghi
-- kết thúc, nên hai phiên cùng đọc một đầu chuỗi không thể cùng nối vào đó (AC-F02-18). SECURITY DEFINER với search_path
-- cố định và tên bảng đủ schema: chạy được dưới quyền tối thiểu mà không bị chiếm search_path.
CREATE FUNCTION audit_log_chain() RETURNS trigger LANGUAGE plpgsql SECURITY DEFINER
  SET search_path = pg_catalog, public AS $$
DECLARE last_seq bigint; last_hash char(64);
BEGIN
  PERFORM pg_advisory_xact_lock(hashtext('cuunan.audit_log'));
  SELECT seq, hash INTO last_seq, last_hash FROM cuunan.audit_log ORDER BY seq DESC LIMIT 1;
  IF last_seq IS NULL THEN
    IF NEW.seq <> 0 OR NEW.prev_hash <> repeat('0', 64) THEN
      RAISE EXCEPTION 'audit_log: dòng đầu phải là seq 0 nối với khối gốc';
    END IF;
  ELSIF NEW.seq <> last_seq + 1 OR NEW.prev_hash <> last_hash THEN
    RAISE EXCEPTION 'audit_log: chuỗi băm đứt tại seq %', NEW.seq;
  END IF;
  RETURN NEW;
END $$;
CREATE TRIGGER audit_log_chain_check BEFORE INSERT ON audit_log
  FOR EACH ROW EXECUTE FUNCTION audit_log_chain();

-- -----------------------------------------------------------------------------
-- 11. Hàng đợi cho bàn trực (khớp triage.sort_key: P1 → chờ duyệt → P2 → P3)
-- -----------------------------------------------------------------------------
CREATE VIEW v_queue AS
SELECT i.incident_id, i.ticket_code, i.state, i.current_priority, i.people_count, i.vulnerable,
       i.commune_code, i.location_resolution, i.credibility, i.first_reported_at,
       t.urgency, t.rationale_vi, t.rule_hits
FROM incident i
LEFT JOIN LATERAL (
  SELECT urgency, rationale_vi, rule_hits FROM triage_decision d
  WHERE d.incident_id = i.incident_id ORDER BY created_at DESC LIMIT 1
) t ON true
WHERE i.state NOT IN ('RESOLVED', 'REJECTED')
ORDER BY CASE i.current_priority WHEN 'P1' THEN 0 WHEN 'CHO_NGUOI_DUYET' THEN 1 WHEN 'P2' THEN 2 ELSE 3 END,
         t.urgency DESC NULLS LAST;

-- -----------------------------------------------------------------------------
-- 12. Vai trò và quyền tối thiểu
-- -----------------------------------------------------------------------------
DO $$
BEGIN
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cuunan_app') THEN CREATE ROLE cuunan_app NOLOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cuunan_readonly') THEN CREATE ROLE cuunan_readonly NOLOGIN; END IF;
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cuunan_pii') THEN CREATE ROLE cuunan_pii NOLOGIN; END IF;
  -- F02 D11 (T042): vai trò đăng nhập của ứng dụng, chỉ mang quyền của cuunan_app; không đặt mật khẩu ở đây. Người vận
  -- hành đặt bằng ALTER ROLE cuunan_app_login PASSWORD … sau khi nạp lược đồ; compose và CI đăng nhập bằng vai trò này,
  -- không bằng chủ sở hữu.
  IF NOT EXISTS (SELECT 1 FROM pg_roles WHERE rolname = 'cuunan_app_login') THEN
    CREATE ROLE cuunan_app_login LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE INHERIT IN ROLE cuunan_app;
  END IF;
END $$;

REVOKE ALL ON SCHEMA pii FROM PUBLIC;
GRANT USAGE ON SCHEMA cuunan TO cuunan_app, cuunan_readonly;
GRANT SELECT, INSERT, UPDATE ON ALL TABLES IN SCHEMA cuunan TO cuunan_app;
GRANT DELETE ON intake_idempotency TO cuunan_app;                 -- dọn khóa quá hạn, giữ report và biên nhận
REVOKE UPDATE, DELETE, TRUNCATE ON audit_log FROM cuunan_app;      -- nhật ký: chỉ INSERT + SELECT
REVOKE ALL ON FUNCTION audit_log_chain() FROM PUBLIC;               -- hàm trigger: chỉ trigger gọi
GRANT SELECT ON ALL TABLES IN SCHEMA cuunan TO cuunan_readonly;
GRANT USAGE ON SCHEMA pii TO cuunan_pii;
GRANT SELECT, INSERT, DELETE ON pii.contact TO cuunan_pii;
GRANT SELECT, INSERT, UPDATE ON pii.audio TO cuunan_pii;           -- purge là UPDATE (xóa byte, giữ bản ghi)          -- ứng dụng chỉ giữ contact_ref
