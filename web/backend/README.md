# HTKWeb — Hướng dẫn cài đặt và chạy hệ thống

HTKWeb là ứng dụng dịch Anh–Việt cho văn bản và bài báo y khoa. Hệ thống gồm bốn thành phần:

```text
Trình duyệt
    ↓
Next.js frontend (localhost:3000)
    ↓
FastAPI backend (localhost:8000)
    ├── PostgreSQL (localhost:5432)
    └── Kaggle/ngrok Translation API
            ↓
       MADLAD-400 3B + LoRA
```

Hướng dẫn này ưu tiên chạy PostgreSQL và backend bằng Docker. Cách này tránh lỗi thư viện native
GTK/Pango của WeasyPrint trên Windows và giữ được chức năng xuất PDF.

## 1. Yêu cầu

- Docker Desktop đang chạy.
- Node.js 22 và npm nếu chạy frontend ở chế độ development.
- Tài khoản Kaggle đã xác minh số điện thoại để dùng GPU và Internet.
- Tài khoản ngrok miễn phí.
- Các cổng `3000`, `5432`, `8000` và `8080` chưa bị ứng dụng khác sử dụng.

Thư mục dự án trong các ví dụ:

```text
C:\path\to\machine-translation-model\web
```

## 2. Tạo Translation API bằng Kaggle và ngrok

Backend không tải model 3B về máy local. Model chạy trên GPU Kaggle và được công khai tạm thời
qua ngrok.

### 2.1. Lấy ngrok auth token

1. Đăng ký hoặc đăng nhập tại <https://dashboard.ngrok.com>.
2. Mở <https://dashboard.ngrok.com/get-started/your-authtoken>.
3. Sao chép auth token. Không commit token này vào Git.

### 2.2. Mở notebook inference trên Kaggle

Notebook có sẵn tại:

```text
model/notebooks/kaggle_inference.ipynb
```

1. Tạo Kaggle Notebook mới và import file trên.
2. Mở `Settings`.
3. Chọn `Accelerator → GPU T4 x2`, `GPU T4 x1` hoặc `GPU P100`.
4. Bật Internet trong `Environment Preferences` hoặc `Session Options`.
5. Nếu GPU và Internet bị khóa, xác minh số điện thoại tại <https://www.kaggle.com/settings>,
   tải lại trang và tạo một bản `Copy & Edit` mới.

Kiểm tra GPU:

```python
import torch

print("CUDA available:", torch.cuda.is_available())
print("GPU:", torch.cuda.get_device_name(0) if torch.cuda.is_available() else "None")
```

Kết quả cần có `CUDA available: True`.

### 2.3. Cài dependency và chạy model

Chạy tất cả cell trong notebook từ trên xuống. Nếu pip báo `Temporary failure in name
resolution`, Internet của notebook chưa được bật.

Trong cell ngrok, điền token:

```python
NGROK_TOKEN = "ngrok_token_cua_ban"
```

Cell cuối sẽ in ra:

```text
PUBLIC API URL: https://example.ngrok-free.app
Health check:   https://example.ngrok-free.app/health
Translate:      https://example.ngrok-free.app/translate
API docs:       https://example.ngrok-free.app/docs
```

URL backend cần là URL đầy đủ kết thúc bằng `/translate`.

Kiểm tra model API bằng PowerShell:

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

Giữ notebook Kaggle chạy trong suốt thời gian dùng web. URL ngrok miễn phí thường thay đổi sau
khi restart session; khi đó phải cập nhật `.env` và restart backend.

## 3. Cấu hình backend

Mở PowerShell:

```powershell
cd C:\path\to\machine-translation-model\web\backend
Copy-Item .env.example .env
```

Mở `backend/.env` và cấu hình:

```dotenv
HTK_APP_ENV=development
HTK_DEBUG=false
HTK_JWT_SECRET_KEY=thay-bang-mot-chuoi-bi-mat-dai-va-ngau-nhien
HTK_CORS_ALLOWED_ORIGINS=http://localhost:3000

HTK_TRANSLATION_MODEL_ID=NguyenAn05/MedEV-MADLAD400-3B-LoRA
HTK_TRANSLATION_CHUNK_WORD_LIMIT=120
HTK_TRANSLATION_MAX_NEW_TOKENS=200
HTK_TRANSLATION_ENDPOINT_URL=https://example.ngrok-free.app/translate
HTK_TRANSLATION_ENDPOINT_TOKEN=
HTK_TRANSLATION_REQUEST_TIMEOUT_SECONDS=120
```

Khi dùng Kaggle/ngrok, `HTK_TRANSLATION_ENDPOINT_TOKEN` phải để trống. Ngrok auth token chỉ nằm
trong notebook Kaggle.

Backend chia văn bản dài thành từng chunk tối đa ba câu và 120 từ. Đây là khoảng an toàn cho
model có context đầu vào khoảng 200 SentencePiece token.

## 4. Build database và backend từ đầu bằng Docker

### 4.1. Build image

```powershell
cd C:\path\to\machine-translation-model\web\backend
docker compose build api
```

### 4.2. Khởi động PostgreSQL

```powershell
docker compose up -d database
docker compose ps
```

Chờ database có trạng thái `healthy`:

```text
backend-database-1   Up ... (healthy)   0.0.0.0:5432->5432/tcp
```

### 4.3. Chạy migration

```powershell
docker compose run --rm api alembic upgrade head
```

Kiểm tra revision:

```powershell
docker compose run --rm api alembic current
```

Kết quả mong đợi:

```text
20260824_04 (head)
```

### 4.4. Tạo tài khoản demo

```powershell
docker compose run --rm api seed-auth-data
```

Tài khoản local:

| Vai trò | Email | Mật khẩu |
|---|---|---|
| Admin | `admin@example.com` | `12345678` |
| User | `user@example.com` | `12345678` |

Không sử dụng các mật khẩu demo này trên môi trường production.

### 4.5. Seed 15 bài báo y khoa Open Access

```powershell
docker compose run --rm api seed-open-access-articles
```

Seed lấy bài từ Europe PMC trong năm nhóm y khoa: tim mạch, ung thư, thần kinh, dinh dưỡng và
y tế công cộng. Nhánh lấy bù cũng bị giới hạn trong các chủ đề này.

15 bài được chia thành:

- 5 bài `under_200` — 160 token ước tính.
- 5 bài `exactly_200` — 200 token ước tính.
- 5 bài `over_200` — trên 200, tối đa 360 token ước tính.

Token seed là số từ phân tách bằng khoảng trắng, không phải SentencePiece token thực của model.

Europe PMC đôi khi trả `429` hoặc `503`; client sẽ retry ba lần rồi bỏ qua bài lỗi và tiếp tục.

Kiểm tra số lượng:

```powershell
docker compose exec database psql -U postgres -d medical_translation -c "SELECT source_metadata->>'seed_token_bucket' AS token_group, COUNT(*) FROM articles WHERE source_metadata ? 'seed_token_bucket' GROUP BY token_group ORDER BY token_group;"
```

### 4.6. Khởi động backend

```powershell
docker compose up -d api adminer
docker compose ps
docker compose logs -f api
```

Khi thấy `Application startup complete`, nhấn `Ctrl+C` để ngừng xem log; container vẫn chạy.

Các địa chỉ:

- Health: <http://localhost:8000/api/v1/health>
- Swagger: <http://localhost:8000/docs>
- OpenAPI: <http://localhost:8000/openapi.json>
- Adminer: <http://localhost:8080>

Thông tin Adminer:

```text
System: PostgreSQL
Server: database
Username: postgres
Password: postgres
Database: medical_translation
```

## 5. Build và chạy frontend

### Phương án A — Development bằng npm

```powershell
cd C:\path\to\machine-translation-model\web\frontend
Copy-Item .env.local.example .env.local
npm.cmd ci
npm.cmd run dev
```

`frontend/.env.local` cần có:

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

Mở <http://localhost:3000>.

### Phương án B — Production build bằng Docker

Tạo `frontend/.env`:

```dotenv
NEXT_PUBLIC_API_URL=http://localhost:8000/api/v1
```

Sau đó:

```powershell
cd C:\path\to\machine-translation-model\web\frontend
docker compose up -d --build
docker compose ps
docker compose logs -f frontend
```

Mở <http://localhost:3000>.

Không chạy đồng thời frontend Docker và `npm run dev`, vì cả hai đều dùng cổng 3000.

## 6. Kiểm tra luồng hoàn chỉnh

1. Đảm bảo notebook Kaggle còn chạy.
2. Mở <http://localhost:3000>.
3. Đăng nhập bằng `user@example.com / 12345678`.
4. Mở `Translate`, nhập văn bản y khoa tiếng Anh và dịch.
5. Mở một bài báo, chọn `Translate article`.
6. Sau khi dịch bài báo, chọn `Export PDF`.
7. Mở `History` để xem lại bản dịch đã lưu.

Văn bản nhập tay không tạo article-history record nên không có nút PDF. Dịch nguyên bài báo được
lưu vào history và có thể xuất PDF từ màn hình dịch hoặc lịch sử.

## 7. API chính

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

Payload dịch văn bản nhập tay:

```json
{
  "text": "English medical text"
}
```

## 8. Kiểm thử

Frontend:

```powershell
cd C:\path\to\machine-translation-model\web\frontend
npm.cmd test
npm.cmd run build
```

Backend local:

```powershell
cd C:\path\to\machine-translation-model\web\backend
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\ruff.exe check .
```

Trên Windows, toàn bộ test suite cần GTK/Pango để import WeasyPrint. Nếu chưa cài các thư viện
native này, chạy test backend trong CI/Linux hoặc chỉ chạy các test không import PDF renderer.
Docker image hiện tại là image runtime, không đóng gói pytest và source test.

## 9. Lệnh vận hành thường dùng

Xem trạng thái:

```powershell
docker compose ps
```

Xem log backend:

```powershell
docker compose logs -f api
```

Restart backend sau khi đổi URL ngrok:

```powershell
docker compose up -d --force-recreate api
```

Build lại sau khi sửa code backend:

```powershell
docker compose up -d --build api
```

Dừng backend stack nhưng giữ dữ liệu PostgreSQL:

```powershell
docker compose down
```

Không dùng `docker compose down -v` nếu cần giữ dữ liệu, vì `-v` xóa PostgreSQL volume.

## 10. Dừng và khởi động lại hệ thống

### Dừng frontend chạy bằng npm

Tại terminal đang chạy `npm.cmd run dev`, nhấn:

```text
Ctrl+C
```

Nếu terminal đã đóng nhưng Node.js vẫn giữ cổng 3000, tìm process:

```powershell
Get-NetTCPConnection -LocalPort 3000 |
    Select-Object LocalAddress, LocalPort, State, OwningProcess
```

Kiểm tra đúng process trước khi dừng:

```powershell
Get-CimInstance Win32_Process -Filter "ProcessId = PID_CAN_KIEM_TRA" |
    Select-Object ProcessId, Name, CommandLine
```

Sau khi xác nhận đó là Next.js development server:

```powershell
Stop-Process -Id PID_CUA_NEXTJS
```

### Dừng frontend Docker

```powershell
cd C:\path\to\machine-translation-model\web\frontend
docker compose stop frontend
```

`stop` chỉ dừng container và giữ lại container để khởi động nhanh bằng:

```powershell
docker compose start frontend
```

Dừng và xóa container/network frontend:

```powershell
docker compose down
```

### Dừng riêng backend API

```powershell
cd C:\path\to\machine-translation-model\web\backend
docker compose stop api
```

Khởi động lại API mà không build lại:

```powershell
docker compose start api
```

Restart API:

```powershell
docker compose restart api
```

### Dừng PostgreSQL

Chỉ dừng database sau khi các lệnh migration/seed đã kết thúc:

```powershell
cd C:\path\to\machine-translation-model\web\backend
docker compose stop database
```

Khởi động lại:

```powershell
docker compose start database
```

### Dừng toàn bộ backend stack nhưng giữ dữ liệu

```powershell
cd C:\path\to\machine-translation-model\web\backend
docker compose down
```

Lệnh này xóa container và network nhưng giữ volume PostgreSQL. Lần sau chạy lại:

```powershell
docker compose up -d database api adminer
```

### Dừng toàn bộ container của cả frontend và backend

Vì frontend và backend dùng hai file Compose khác nhau, chạy cả hai:

```powershell
cd C:\path\to\machine-translation-model\web\frontend
docker compose down

cd C:\path\to\machine-translation-model\web\backend
docker compose down
```

Kiểm tra container còn chạy:

```powershell
docker ps
```

### Xóa cả dữ liệu PostgreSQL — chỉ dùng khi muốn reset hoàn toàn

> Cảnh báo: lệnh sau xóa vĩnh viễn database local, bao gồm users, articles, favorites,
> translations và history.

```powershell
cd C:\path\to\machine-translation-model\web\backend
docker compose down -v
```

Sau khi xóa volume, phải tạo lại database:

```powershell
docker compose up -d database
docker compose run --rm api alembic upgrade head
docker compose run --rm api seed-auth-data
docker compose run --rm api seed-open-access-articles
docker compose up -d api adminer
```

### Dừng Kaggle/ngrok model API

Trong Kaggle, chọn `Stop Session` hoặc `Interrupt Kernel`. Khi session dừng:

- URL ngrok không còn hoạt động.
- Backend vẫn có thể chạy nhưng yêu cầu dịch sẽ trả lỗi endpoint unavailable.
- Dữ liệu PostgreSQL và lịch sử cũ không bị ảnh hưởng.

Khi chạy lại notebook, ngrok thường cấp URL mới. Cập nhật `backend/.env` rồi recreate API:

```powershell
cd C:\path\to\machine-translation-model\web\backend
docker compose up -d --force-recreate api
```

### Dừng Docker Desktop

Trước tiên nên chạy `docker compose down` cho frontend và backend. Sau đó chọn biểu tượng Docker
Desktop trong system tray và chọn `Quit Docker Desktop`.

Không tắt cưỡng bức Docker Desktop trong lúc PostgreSQL đang ghi dữ liệu.

## 11. Xử lý lỗi thường gặp

### `ConnectionRefusedError` khi migration

```powershell
docker compose up -d database
docker compose ps
```

Chỉ migration sau khi database là `healthy`.

### `relation "users" does not exist`

```powershell
docker compose run --rm api alembic upgrade head
docker compose run --rm api seed-auth-data
```

### `libgobject-2.0-0` hoặc WeasyPrint trên Windows

Không chạy backend trực tiếp bằng Uvicorn trên Windows. Dùng backend Docker:

```powershell
docker compose up -d --build api
```

### Europe PMC trả `503`

Client tự retry. Build image mới nhất và chạy seed lại:

```powershell
docker compose build api
docker compose run --rm api seed-open-access-articles
```

### Port 3000 đang được sử dụng

Kiểm tra frontend Docker:

```powershell
docker ps --filter publish=3000
```

Nếu muốn dùng npm development, dừng frontend Docker:

```powershell
cd C:\path\to\machine-translation-model\web\frontend
docker compose down
npm.cmd run dev
```

### Frontend chạy cổng 3001 và bị CORS

Nên giải phóng cổng 3000. Nếu cần dùng 3001, sửa backend `.env`:

```dotenv
HTK_CORS_ALLOWED_ORIGINS=http://localhost:3000,http://localhost:3001
```

Sau đó:

```powershell
docker compose up -d --force-recreate api
```

### Dịch báo endpoint không khả dụng

1. Kiểm tra notebook Kaggle vẫn chạy.
2. Mở URL `/health` của ngrok.
3. Kiểm tra `HTK_TRANSLATION_ENDPOINT_URL` kết thúc bằng `/translate`.
4. Để `HTK_TRANSLATION_ENDPOINT_TOKEN=` trống khi dùng Kaggle.
5. Restart backend container.

## 12. Khởi động lại hệ thống hằng ngày

1. Chạy notebook Kaggle và lấy URL ngrok mới.
2. Cập nhật `backend/.env`.
3. Chạy backend:

```powershell
cd C:\path\to\machine-translation-model\web\backend
docker compose up -d database api
```

4. Chạy frontend:

```powershell
cd C:\path\to\machine-translation-model\web\frontend
npm.cmd run dev
```

5. Mở <http://localhost:3000>.
