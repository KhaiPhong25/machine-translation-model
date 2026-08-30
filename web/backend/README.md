# MedEV Web Backend — FastAPI, PostgreSQL và Translation Integration

Backend cung cấp REST API cho ứng dụng dịch bài báo y khoa Anh–Việt. Hệ thống quản lý authentication, articles, favorites, translation history, PDF export và gọi model MedEV qua một remote inference endpoint.

## Kiến trúc runtime

```text
Next.js frontend
  ↓ HTTP /api/v1
FastAPI backend
  ├── PostgreSQL
  ├── Europe PMC API
  ├── WeasyPrint PDF renderer
  └── Remote translation endpoint
        ├── Kaggle + ngrok (flow demo)
        └── Hugging Face Inference Endpoint (flow triển khai riêng)
```

Backend không tải MADLAD-400 3B vào container. Mỗi source chunk được gửi tới model endpoint qua HTTP, sau đó kết quả được ghép đúng thứ tự và lưu vào PostgreSQL đối với luồng dịch bài báo.

## Chức năng hiện có

- Đăng ký, đăng nhập, refresh token và logout bằng JWT.
- Hash password bằng Argon2.
- Duyệt, tìm kiếm, lọc, sắp xếp và phân trang article.
- Seed bài báo y khoa Open Access từ Europe PMC.
- Favorites theo từng user.
- Dịch text nhập tay và dịch article.
- Chunking nội dung dài theo giới hạn từ và tối đa ba câu/chunk.
- Translation history được scope theo user.
- Xuất bản dịch article thành PDF song ngữ.
- Alembic migrations, Swagger/OpenAPI, unit và integration tests.

## Cấu trúc

```text
backend/
├── app/
│   ├── api/                    # API router tổng
│   ├── core/                   # config, database và shared models
│   └── modules/
│       ├── auth/
│       ├── articles/
│       ├── favorites/
│       ├── health/
│       └── translations/
├── deployment/
│   └── huggingface_endpoint/   # custom HF handler + requirements
├── migrations/                 # Alembic migrations
├── tests/
│   ├── unit/
│   └── integration/
├── .env.example
├── alembic.ini
├── docker-compose.yml
├── Dockerfile
├── pyproject.toml
└── uv.lock
```

## Yêu cầu

### Flow Docker được khuyến nghị

- Docker Desktop đang chạy.
- Kaggle account đã bật GPU/Internet nếu dùng inference notebook.
- ngrok account và auth token nếu dùng flow Kaggle.
- Các port `3000`, `5432`, `8000`, `8080` chưa bị chiếm.

### Flow local development

- Python 3.12.
- PostgreSQL 16 hoặc database tương thích.
- GTK/Pango native libraries để dùng WeasyPrint trên Windows.

Nếu không muốn cài GTK/Pango trên Windows, dùng Docker backend.

## Flow chuẩn chạy toàn hệ thống

```text
1. Chạy Kaggle inference notebook
2. Lấy public ngrok URL kết thúc bằng /translate
3. Cấu hình backend .env
4. Build backend image
5. Start PostgreSQL
6. Run Alembic migrations
7. Seed demo users
8. Seed medical articles
9. Start FastAPI
10. Start frontend
11. Chạy demo end-to-end
```

## 1. Khởi chạy Translation API trên Kaggle

Notebook nằm tại:

```text
../../model/notebooks/kaggle_inference.ipynb
```

1. Import notebook vào Kaggle.
2. Bật GPU accelerator và Internet.
3. Chạy các cell từ trên xuống.
4. Điền ngrok auth token vào biến `NGROK_TOKEN`.
5. Giữ notebook session hoạt động.

Kết quả mong đợi:

```text
PUBLIC API URL: https://example.ngrok-free.app
Health check:   https://example.ngrok-free.app/health
Translate:      https://example.ngrok-free.app/translate
API docs:       https://example.ngrok-free.app/docs
```

Kiểm tra endpoint bằng PowerShell:

```powershell
$body = @{
    text = "The patient was diagnosed with acute myocardial infarction."
    max_new_tokens = 200
} | ConvertTo-Json

Invoke-RestMethod `
    -Uri "https://example.ngrok-free.app/translate" `
    -Method Post `
    -ContentType "application/json" `
    -Headers @{ "ngrok-skip-browser-warning" = "true" } `
    -Body $body
```

URL ngrok miễn phí thường thay đổi khi session restart.

## 2. Cấu hình backend

Từ thư mục `web/backend`:

```powershell
Copy-Item .env.example .env
```

Cấu hình khuyến nghị cho Kaggle/ngrok:

```dotenv
HTK_APP_NAME=Medical Article Translation API
HTK_APP_ENV=development
HTK_DEBUG=false
HTK_API_V1_PREFIX=/api/v1
HTK_OPENAPI_URL=/openapi.json
HTK_DOCS_URL=/docs
HTK_REDOC_URL=/redoc

HTK_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/medical_translation

HTK_JWT_SECRET_KEY=replace-with-a-long-random-secret
HTK_JWT_ALGORITHM=HS256
HTK_ACCESS_TOKEN_EXPIRE_MINUTES=15
HTK_REFRESH_TOKEN_EXPIRE_DAYS=7
HTK_CORS_ALLOWED_ORIGINS=http://localhost:3000

HTK_TRANSLATION_MODEL_ID=NguyenAn05/MedEV-MADLAD400-3B-LoRA
HTK_TRANSLATION_CHUNK_WORD_LIMIT=120
HTK_TRANSLATION_MAX_NEW_TOKENS=200
HTK_TRANSLATION_ENDPOINT_URL=https://example.ngrok-free.app/translate
HTK_TRANSLATION_ENDPOINT_TOKEN=
HTK_TRANSLATION_REQUEST_TIMEOUT_SECONDS=120
```

Không commit `.env`. Khi dùng Kaggle/ngrok, `HTK_TRANSLATION_ENDPOINT_TOKEN` để trống. Ngrok auth token chỉ đặt trong notebook.

### Biến môi trường khi chạy Docker Compose

`docker-compose.yml` hiện truyền các biến sau từ `.env` vào API container:

```text
HTK_JWT_SECRET_KEY
HTK_CORS_ALLOWED_ORIGINS
HTK_TRANSLATION_ENDPOINT_URL
HTK_TRANSLATION_ENDPOINT_TOKEN
HTK_TRANSLATION_CHUNK_WORD_LIMIT
```

Database URL được Compose đặt thành hostname `database`. Các setting khác dùng default trong `app/core/config.py`, gồm model ID `NguyenAn05/MedEV-MADLAD400-3B-LoRA`, max new tokens `200` và timeout `120` giây. Việc đổi ba giá trị này trong `.env` hiện chỉ có tác dụng với flow chạy backend trực tiếp; Compose chưa forward chúng vào container.

## 3. Chạy PostgreSQL và backend bằng Docker

### Build API image

```powershell
docker compose build api
```

### Start database

```powershell
docker compose up -d database
docker compose ps
```

Chờ service `database` chuyển sang `healthy`.

### Chạy migrations

```powershell
docker compose run --rm api alembic upgrade head
docker compose run --rm api alembic current
```

Revision mong đợi:

```text
20260824_04 (head)
```

### Seed tài khoản demo

```powershell
docker compose run --rm api seed-auth-data
```

| Role | Email | Password |
|---|---|---|
| Admin | `admin@example.com` | `12345678` |
| User | `user@example.com` | `12345678` |

Không dùng các credential demo này trong production.

### Seed 15 bài báo y khoa

```powershell
docker compose run --rm api seed-open-access-articles
```

Seed lấy Open Access articles từ Europe PMC theo năm nhóm: cardiovascular, oncology, neurology, nutrition và public health. Dữ liệu được chia thành các bucket `under_200`, `exactly_200` và `over_200` theo whitespace token để phục vụ demo chunking.

Europe PMC có thể trả `429` hoặc `503`; client retry ba lần rồi bỏ qua record lỗi.

Kiểm tra số lượng seed:

```powershell
docker compose exec database psql -U postgres -d medical_translation -c "SELECT source_metadata->>'seed_token_bucket' AS token_group, COUNT(*) FROM articles WHERE source_metadata ? 'seed_token_bucket' GROUP BY token_group ORDER BY token_group;"
```

### Start API và Adminer

```powershell
docker compose up -d api adminer
docker compose ps
docker compose logs -f api
```

Các địa chỉ:

| Service | URL |
|---|---|
| Health | <http://localhost:8000/api/v1/health> |
| Swagger | <http://localhost:8000/docs> |
| ReDoc | <http://localhost:8000/redoc> |
| OpenAPI | <http://localhost:8000/openapi.json> |
| Adminer | <http://localhost:8080> |

Adminer connection:

```text
System: PostgreSQL
Server: database
Username: postgres
Password: postgres
Database: medical_translation
```

## 4. Chạy backend local cho development/test

Flow này yêu cầu PostgreSQL đang chạy và native libraries của WeasyPrint.

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip
.\.venv\Scripts\python.exe -m pip install -e ".[dev]"
```

Tạo `.env` như phần cấu hình. Với PostgreSQL expose ở local port 5432:

```dotenv
HTK_DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/medical_translation
```

Chạy migration, seed và API:

```powershell
.\.venv\Scripts\alembic.exe upgrade head
.\.venv\Scripts\seed-auth-data.exe
.\.venv\Scripts\seed-open-access-articles.exe
.\.venv\Scripts\uvicorn.exe app.main:app --reload --host 0.0.0.0 --port 8000
```

## 5. API contract chính

Tất cả application routes dùng prefix `/api/v1`.

### Health

```text
GET /api/v1/health
```

### Authentication

```text
POST /api/v1/auth/register
POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
```

### Articles và Favorites

```text
GET    /api/v1/articles
GET    /api/v1/articles/{article_id}
POST   /api/v1/articles/{article_id}/save
DELETE /api/v1/articles/{article_id}/save
GET    /api/v1/favorites
```

### Translation

```text
POST /api/v1/translations/translate
POST /api/v1/articles/{article_id}/translate
GET  /api/v1/translations
GET  /api/v1/translations/{translation_id}
GET  /api/v1/translations/{translation_id}/export.pdf
```

Text translation payload:

```json
{
  "text": "English medical text"
}
```

Endpoint yêu cầu Bearer access token. Text nhập tay không tạo history record và không có PDF. Dịch article tạo record riêng theo user và có thể export PDF.

## 6. Translation flow

```text
Authenticated request
  → validate source text/article
  → split theo tối đa 120 whitespace words và tối đa 3 câu/chunk
  → gọi remote endpoint lần lượt cho từng chunk
  → ghép Vietnamese chunks đúng thứ tự
  → text input: trả response, không lưu history
  → article input: lưu Translation record theo user
  → cho phép xem history và export bilingual PDF
```

Backend nhận cả response shape của Kaggle notebook (`translated_text`) và custom Hugging Face handler (`translated_text_vi`). Model/service error được map thành HTTP 503 mà không trả stack trace cho client.

## 7. Chạy frontend

Frontend có tài liệu riêng tại `../frontend/README.md`. Development flow nhanh:

```powershell
cd ..\frontend
Copy-Item .env.local.example .env.local
npm.cmd ci
npm.cmd run dev
```

Mở <http://localhost:3000>.

## 8. Demo end-to-end

1. Đảm bảo Kaggle notebook và ngrok tunnel còn chạy.
2. Kiểm tra backend health và Swagger.
3. Mở frontend và đăng nhập `user@example.com / 12345678`.
4. Duyệt hoặc tìm một bài báo.
5. Add/remove favorite.
6. Chọn `Translate article`.
7. Xem original English và Vietnamese result.
8. Mở History và mở lại record.
9. Export PDF.
10. Có thể vào trang Translate để thử text input không lưu history.

## 9. Kiểm thử và lint

Sau khi đã cài `.[dev]`:

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\ruff.exe check .
```

Chạy một nhóm test:

```powershell
.\.venv\Scripts\python.exe -m pytest tests\unit
.\.venv\Scripts\python.exe -m pytest tests\integration
```

Trên Windows, import WeasyPrint có thể thất bại nếu thiếu GTK/Pango. Docker image có native runtime libraries nhưng không đóng gói test source hoặc pytest; vì vậy full test suite nên chạy trong local environment đã cài native dependencies hoặc CI/Linux.

## 10. Vận hành thường dùng

Xem trạng thái và log:

```powershell
docker compose ps
docker compose logs -f api
```

Sau khi ngrok URL thay đổi:

```powershell
docker compose up -d --force-recreate api
```

Sau khi sửa backend code:

```powershell
docker compose up -d --build api
```

Dừng stack nhưng giữ PostgreSQL volume:

```powershell
docker compose down
```

Khởi động lại hằng ngày:

```powershell
docker compose up -d database api
```

Không dùng `docker compose down -v` nếu cần giữ dữ liệu. `-v` xóa `postgres_data`, sau đó phải migration và seed lại từ đầu.

## 11. Troubleshooting

### Database chưa healthy hoặc migration bị connection refused

```powershell
docker compose up -d database
docker compose ps
```

Chỉ chạy migration khi database healthy.

### `relation "users" does not exist`

```powershell
docker compose run --rm api alembic upgrade head
docker compose run --rm api seed-auth-data
```

### Translation endpoint unavailable

1. Kiểm tra Kaggle session còn chạy.
2. Mở public URL `/health`.
3. Kiểm tra `HTK_TRANSLATION_ENDPOINT_URL` kết thúc bằng `/translate`.
4. Để `HTK_TRANSLATION_ENDPOINT_TOKEN=` trống với Kaggle.
5. Recreate API container.

```powershell
docker compose up -d --force-recreate api
```

### CORS khi frontend chạy port khác

Ví dụ frontend dùng port 3001:

```dotenv
HTK_CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3001
```

Sau đó recreate API.

### WeasyPrint/GTK/Pango trên Windows

Dùng Docker backend:

```powershell
docker compose up -d --build api
```

### Europe PMC trả 429/503

Seed client tự retry. Có thể chạy seed lại; uniqueness constraint ngăn duplicate article:

```powershell
docker compose run --rm api seed-open-access-articles
```

### Port bị chiếm

Kiểm tra container/process đang dùng port 5432, 8000 hoặc 8080 trước khi dừng. Không chạy đồng thời hai backend stack trên cùng port.

## Security notes

- Thay JWT secret demo bằng chuỗi dài, ngẫu nhiên.
- Không commit `.env`, endpoint token hoặc ngrok token.
- Không dùng demo password trong production.
- Chỉ expose Adminer trong môi trường local/demo.
- PostgreSQL credential trong Compose dành cho local development, không phải production.
